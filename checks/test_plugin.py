import base64
import io
import os
import json
import ssl
import shutil
import subprocess
import struct
import sys
import time
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace as Params
from unittest.mock import Mock, patch

package_root = Path(os.environ.get("ANYSHARIK_TEST_ROOT", Path(__file__).resolve().parents[1] / "anysharik_cloud"))
sys.path.insert(0, str(package_root))
sys.modules["orca"] = Params(base=object, plugin=lambda cls: cls,
                            pages=Params(PagesPluginCapabilityBase=object),
                            printer_agent=Params(PrinterAgentBase=object))
from anysharik_cloud import cloud_api as api, cloud_mqtt as mqtt, storage, plugin as p


class PluginUpdateTests(unittest.TestCase):
    @staticmethod
    def release(tag="v0.10.0", **changes):
        return dict({"tag_name": tag, "draft": False, "prerelease": False,
                     "assets": [{"name": f"anysharik-{tag[1:]}-py3-none-any.whl",
                                 "state": "uploaded"}]}, **changes)

    def test_only_newer_published_stable_wheels_are_advertised(self):
        for tag, expected in (("v0.10.0", "0.10.0"), ("v0.4.1", None),
                              ("v0.4.0", None), ("v1.0.0-rc.1", None),
                              ("invalid", None)):
            self.assertEqual(p._available_plugin_version(self.release(tag), "0.4.1"), expected)
        for changes in ({"draft": True}, {"prerelease": True}, {"assets": []},
                        {"assets": [{"name": "anysharik-0.10.0-py3-none-any.whl", "state": "new"}]}):
            self.assertIsNone(p._available_plugin_version(self.release(**changes), "0.4.1"))

    def test_version_matches_loaded_plugin_header_and_ui(self):
        source = Path(p.__file__).read_text(encoding="utf-8")
        self.assertIn(f'# version = "{p.PLUGIN_VERSION}"', source)
        self.assertIn(f'class="plugin-version">v{p.PLUGIN_VERSION}</span>', p.CloudPage().get_ui())
        self.assertNotIn("__ANYSHARIK_VERSION__", p.CloudPage().get_ui())

    def test_update_request_is_public_bounded_and_closed(self):
        conn = Mock()
        conn.getresponse.return_value.status = 200
        conn.getresponse.return_value.read.return_value = json.dumps(self.release("v99.0.0")).encode()
        with patch.object(p.http.client, "HTTPSConnection", return_value=conn) as factory:
            self.assertEqual(p._fetch_plugin_update(), "99.0.0")
        factory.assert_called_once_with("api.github.com", timeout=5)
        conn.request.assert_called_once_with("GET", "/repos/rkfsociety/AnySharik/releases/latest",
                                            headers={"User-Agent": "AnySharik-update-check",
                                                     "Accept": "application/vnd.github+json"})
        conn.getresponse.return_value.read.assert_called_once_with(256 * 1024 + 1)
        conn.close.assert_called_once()

    def test_update_worker_deduplicates_caches_and_preserves_known_result_offline(self):
        agent = Params(_lock=p.threading.RLock(), _closed=p.threading.Event(),
                       _update_pages=[], _update_next=0.0, _update_known=False,
                       _update_latest=None, _update_worker=Mock(),
                       _check_plugin_update=Mock(), _post=Mock())
        page, other = Mock(), Mock()
        with patch.object(p.time, "monotonic", return_value=100):
            p.CloudAgent.check_plugin_update(agent, page)
            p.CloudAgent.check_plugin_update(agent, page)
            p.CloudAgent.check_plugin_update(agent, other)
            agent._update_worker.submit.assert_called_once_with(agent._check_plugin_update)
            self.assertEqual(agent._update_pages, [page, other])
            with patch.object(p, "_fetch_plugin_update", return_value="99.0.0"):
                p.CloudAgent._check_plugin_update(agent)
            self.assertEqual(agent._update_next, 100 + p._UPDATE_INTERVAL)
            self.assertEqual(agent._post.call_count, 2)
            self.assertEqual(agent._update_pages, [])
            p.CloudAgent.check_plugin_update(agent, page)
            agent._post.assert_called_with(page, {"plugin_latest_version": "99.0.0"})
            agent._update_worker.submit.assert_called_once()
        with patch.object(p.time, "monotonic", return_value=2000):
            p.CloudAgent.check_plugin_update(agent, page)
            with patch.object(p, "_fetch_plugin_update", side_effect=OSError):
                p.CloudAgent._check_plugin_update(agent)
            self.assertEqual(agent._update_next, 2000 + p._UPDATE_RETRY)
            self.assertEqual(agent._update_latest, "99.0.0")
            agent._post.assert_called_with(page, {"plugin_latest_version": "99.0.0"})

    def test_update_errors_do_not_report_a_version(self):
        conn = Mock()
        conn.getresponse.return_value.status = 403
        with patch.object(p.http.client, "HTTPSConnection", return_value=conn):
            with self.assertRaises(OSError):
                p._fetch_plugin_update()
        conn.close.assert_called_once()


class LoginWindowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.profile = Path(tmp.name) / "profile"
        self.process = Mock()
        self.process.poll.return_value = 0
        self.connection = Mock()
        self.clock = 0
        for mocked in (
            patch.object(p, "LOGIN_PROFILE_DIR", self.profile),
            patch.object(p, "_browser_paths", return_value=["browser"]),
            patch.object(p.socket, "create_connection", side_effect=ConnectionRefusedError),
            patch.object(p.subprocess, "Popen", return_value=self.process),
            patch.object(p.http.client, "HTTPConnection", return_value=self.connection),
            patch.object(p.time, "monotonic", lambda: self.clock),
            patch.object(p.time, "sleep", self.advance),
        ):
            mocked.start()
            self.addCleanup(mocked.stop)

    def advance(self, seconds):
        self.clock += seconds

    def test_launcher_exits_but_browser_stays_open(self):
        def respond():
            if self.clock < 2 or 20 <= self.clock < 21 or self.clock >= 45:
                raise ConnectionRefusedError
            return io.BytesIO(b'[{"type":"page"}]')

        self.connection.getresponse.side_effect = respond
        with self.assertRaisesRegex(p.CloudError, "closed"):
            p._login_browser()
        self.assertGreaterEqual(self.clock, 45)
        self.assertLess(self.clock, 55)
        self.assertFalse(self.profile.exists())

    def test_login_can_be_cancelled(self):
        with self.assertRaisesRegex(p.CloudError, "cancelled"):
            p._login_browser(lambda: self.clock >= 1)
        self.assertLess(self.clock, 5)

    def test_browser_never_started(self):
        self.connection.getresponse.side_effect = ConnectionRefusedError
        with self.assertRaisesRegex(p.CloudError, "start"):
            p._login_browser()
        self.assertLess(self.clock, 30)

    def test_live_window_gets_full_sign_in_time(self):
        with patch.object(p, "_login_pages", return_value=[{"type": "page"}]):
            with self.assertRaisesRegex(p.CloudError, "timed out"):
                p._login_browser()
        self.assertEqual(self.clock, 300)
        self.assertTrue(self.profile.exists())


class PluginTests(unittest.TestCase):
    def setUp(self):
        self.state = dict(token="test", email="fake", printer_id=1)
        self.api = Mock()
        self.api.cloud_file_delete_blocker.return_value = None
        mocks = patch.multiple(p, load_state=self.state.copy, save_state=self.state.update,
                               CloudApi=Mock(return_value=self.api), MqttTelemetry=Mock())
        mocks.start()
        self.addCleanup(mocks.stop)
        self.agent = p.CloudAgent()
        self.page = Mock()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "job.3mf"
        with zipfile.ZipFile(self.path, "w") as z:
            for i in (10, 1):
                z.writestr(f"Metadata/plate_{i}.gcode", str(i))

    def test_exact_plate(self):
        path, tmp = p.extract_gcode(self.path, 1)
        self.addCleanup(tmp.unlink)
        self.assertEqual(path.read_text(), "1")

    def test_print_name_survives_orca_plate_extraction(self):
        path, tmp = p.extract_gcode(self.path, 1, project_name="folder/3DBenchy")
        self.addCleanup(tmp.unlink)
        self.assertRegex(path.name, r"^3DBenchy-job-[a-z0-9_]{8}\.gcode$")
        self.assertEqual(p._normalize_status({"project": {"name": path.stem}})["file"], "3DBenchy")
        self.assertEqual(p._normalize_status({"project": {"name": "3DBenchy-anysharik-abcd1234.gcode"}})["file"], "3DBenchy")

    def test_print_name_fallback_and_unique_repeated_upload(self):
        first, first_tmp = p.extract_gcode(self.path, 1)
        self.addCleanup(first_tmp.unlink)
        second, second_tmp = p.extract_gcode(self.path, 1)
        self.addCleanup(second_tmp.unlink)
        self.assertRegex(first.name, r"^job-job-[a-z0-9_]{8}\.gcode$")
        self.assertNotEqual(first.name, second.name)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_direct_gcode_keeps_original_name(self):
        original = self.path.with_name("3DBenchy.gcode")
        original.write_bytes(b"gcode")
        path, tmp = p.extract_gcode(original, project_name="Other")
        self.assertEqual(path, original)
        self.assertIsNone(tmp)

    def test_cloud_upload_uses_unbranded_extracted_filename(self):
        path, tmp = p.extract_gcode(self.path, 1, project_name="3DBenchy")
        self.addCleanup(tmp.unlink)
        client = api.CloudApi()
        client.request = Mock(side_effect=[
            {"data": {"id": 1, "preSignUrl": "https://example.invalid/upload"}},
            {"data": {"id": 2}}, {},
        ])
        with patch.object(api.urllib.request, "urlopen", return_value=io.BytesIO()):
            client.upload_and_print(1, path, start=False)
        self.assertEqual(client.request.call_args_list[0].args[2]["name"], path.name)
        self.assertNotIn("anysharik", path.name.lower())

    def test_online_printer_reports_job_lifecycle(self):
        project = {"name": "3DBenchy", "task_id": 12, "print_status": 9, "progress": 0, "pause": 0}
        raw = {"device_status": 1, "is_printing": 2, "project": project, "progress": 0}
        self.assertEqual(p._normalize_status(raw)["state"], "Preparing")
        project.update(print_status=1, progress=36)
        status = p._normalize_status(raw)
        self.assertEqual((status["state"], status["progress"], status["file"]), ("Printing", 36, "3DBenchy"))
        project["pause"] = 1
        self.assertEqual(p._normalize_status(raw)["state"], "Paused")
        for code, state in [(2, "Completed"), (3, "Stopped")]:
            project["print_status"] = code
            self.assertEqual(p._normalize_status(raw)["state"], state)
        raw["project"] = None
        self.assertEqual(p._normalize_status(raw)["state"], "Printing")
        raw["is_printing"] = 1
        self.assertEqual(p._normalize_status(raw)["state"], "Ready")

    def test_busy_printer_without_project_lifecycle_is_not_ready(self):
        for flag in (2, "2"):
            for project in (None, {}, {"name": "Phone holder", "task_id": 12}):
                with self.subTest(flag=flag, project=project):
                    raw = {"device_status": 1, "is_printing": flag, "project": project,
                           "parameter": {"curr_nozzle_temp": 246, "target_nozzle_temp": 245}}
                    self.assertEqual(p._normalize_status(raw)["state"], "Printing")
                    self.assertFalse(api.can_move(raw))
                    self.assertEqual(p._normalize_status({"data": raw})["state"], "Printing")
        raw = {"device_status": 1, "is_printing": 2,
               "project": {"name": "Phone holder", "pause": 1}}
        self.assertEqual(p._normalize_status(raw)["state"], "Paused")
        raw["device_status"] = 2
        self.assertEqual(p._normalize_status(raw)["state"], "Offline")
        raw = {"device_status": 1, "is_printing": 1,
               "parameter": {"curr_nozzle_temp": 246, "target_nozzle_temp": 245}}
        self.assertEqual(p._normalize_status(raw)["state"], "Ready")

    def test_http_poll_reports_busy_printer_without_project_status(self):
        self.api.status.return_value = {"id": 1, "device_status": 1, "is_printing": 2,
                                        "project": {"name": "Phone holder", "task_id": 12}}
        self.agent.poll_status_for_page(self.page)
        message = self.page.post_message.call_args.args[0]
        self.assertEqual(message["status"]["state"], "Printing")
        self.assertEqual(message["status"]["file"], "Phone holder")
        self.assertFalse(message["motion"])

    def test_preview_is_scoped_to_job_and_failure_keeps_progress(self):
        raw = {"device_status": 1, "project": {"task_id": 1, "print_status": 1,
                                              "progress": 23, "img": "https://example.com/a.png"}}
        with patch.object(p, "project_thumbnail", side_effect=["preview", TimeoutError()]) as fetch:
            self.assertEqual(self.agent._page_status(1, raw)["thumbnail"], "preview")
            self.assertEqual(self.agent._page_status(1, raw, fetch=False)["thumbnail"], "preview")
            self.assertNotIn("thumbnail", self.agent._page_status(2, raw, fetch=False))
            raw["project"]["img"] += "?renewed"
            self.assertEqual(self.agent._page_status(1, raw)["thumbnail"], "preview")
            raw["project"]["task_id"] = 2
            for _ in range(2):
                status = self.agent._page_status(1, raw)
                self.assertNotIn("thumbnail", status)
                self.assertEqual(status["progress"], 23)
            self.assertEqual(fetch.call_count, 2)
            self.assertNotIn("thumbnail", self.agent._page_status(1, {"device_status": 1}))

    def test_preview_only_loads_bounded_png_from_slice_host(self):
        url = "https://cloud-slice-prod.s3.us-east-2.amazonaws.com/a.png"
        with patch.object(api.urllib.request, "build_opener") as build:
            self.assertFalse(api.project_thumbnail("https://example.com/a.png"))
            build.assert_not_called()
            png = b"\x89PNG\r\n\x1a\n"
            build.return_value.open.side_effect = [io.BytesIO(b"html"), io.BytesIO(png + bytes(262144)), io.BytesIO(png)]
            self.assertFalse(api.project_thumbnail(url))
            self.assertFalse(api.project_thumbnail(url))
            self.assertTrue(api.project_thumbnail(url).startswith("data:image/png;base64,"))

    def test_missing_plate(self):
        with self.assertRaises(p.CloudError):
            _, tmp = p.extract_gcode(self.path, 2)
            self.addCleanup(tmp.unlink)

    def test_local_print_requires_explicit_device(self):
        result = self.agent.start_local_print(Params(filename="job.gcode"), None, lambda: True)
        self.api.upload_and_print.assert_not_called()
        self.assertEqual(result, -7002)

    def test_discovered_printer_prints_selected_plate_once_through_cloud(self):
        params = Params(dev_id="1", filename=self.path, plate_index=10)
        def upload(pid, path, start, *args, **kwargs):
            self.assertEqual((pid, path.read_bytes(), start), (1, b"10", True))
        self.api.upload_and_print.side_effect = upload
        self.assertEqual(self.agent.start_local_print(params, None, None), 0)
        self.api.upload_and_print.assert_called_once()

    def test_cloud_send_verification_does_not_upload(self):
        result = self.agent.start_send_gcode_to_sdcard(
            Params(project_name="verify_job"), None, None, None)
        self.api.upload_and_print.assert_not_called()
        self.assertEqual(result, 0)

    def test_discovery_is_queued_and_cancelled(self):
        agent = self.agent
        agent._poll_worker = Mock()
        agent.callbacks["ssdp"] = Mock()
        self.assertTrue(agent.start_discovery(True, True))
        self.assertTrue(agent.start_discovery(True, True))
        agent._poll_worker.submit.assert_called_once()
        self.api.printers.assert_not_called()
        fn, *args = agent._poll_worker.submit.call_args.args
        agent.start_discovery(False, False)
        fn(*args)
        self.api.printers.assert_not_called()
        agent.callbacks["ssdp"].assert_not_called()

    def test_unload_stops_mqtt_and_rejects_late_work(self):
        agent = self.agent
        agent.mqtt = Mock()
        mqtt_client = agent.mqtt
        agent._camera_sessions = Mock()
        camera = agent._camera_sessions
        agent._page = self.page
        agent._ui_worker = Mock()
        agent._poll_worker = Mock()
        agent.on_unload()
        agent.on_unload()
        mqtt_client.stop.assert_called_once()
        agent._ui_worker.shutdown.assert_called_once_with(wait=False)
        agent._poll_worker.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
        cleanup = agent._ui_worker.submit.call_args.args[0]
        cleanup()
        camera.shutdown.assert_called_once()
        agent._mqtt_state(mqtt_client, 1, {"curr_nozzle_temp": 200})
        self.assertFalse(agent.start_discovery(True, True))
        agent.poll_status_for_page(self.page)
        self.api.status.assert_not_called()
        self.page.post_message.assert_not_called()

    def test_camera_shutdown_releases_event_loop(self):
        camera = p.CameraSessions()
        try:
            self.assertTrue(camera._thread.is_alive())
        finally:
            camera.shutdown()
        camera.shutdown()
        self.assertFalse(camera._thread.is_alive())
        self.assertTrue(camera._loop.is_closed())
        self.assertTrue(camera._http.closed)

    def test_ssdp_matches_orca_local_machine_filter(self):
        self.api.printers.return_value = [{"id": 1, "name": "My Kobra S1", "model": "Anycubic Kobra S1"}]
        callback = Mock()
        self.agent.callbacks["ssdp"] = callback
        self.agent.refresh()
        message = json.loads(callback.call_args.args[0])
        self.assertEqual(message["connect_type"], "lan")
        self.assertEqual(message["bind_state"], "free")
        self.assertEqual(message["dev_ip"], "cloud-universe.anycubic.com")

    def test_print_agent_uses_slicer_cloud_api_identity(self):
        headers = api.CloudApi()._headers()
        self.assertEqual(headers["XX-Device-Type"], "pcf")
        self.assertEqual(headers["XX-Version"], "2.0.0.3")
        self.assertEqual(headers["XX-IS-CN"], "0")

    def test_change_device(self):
        self.agent._start_mqtt({"id": 1})
        callback = p.MqttTelemetry.call_args.args[-1]
        self.agent.select(2)
        callback({"source": 1})
        self.assertNotIn(2, self.agent._status_cache)

    def test_snapshot_relay_is_local_token_scoped_and_expires(self):
        from urllib.request import urlopen
        from urllib.error import HTTPError
        relay=p.SnapshotRelay()
        try:
            self.assertTrue(relay.url.startswith("http://127.0.0.1:"))
            jpeg=bytes.fromhex("ffd8aabbffd9")
            self.assertFalse(relay.publish("invalid"))
            self.assertTrue(relay.publish(base64.b64encode(jpeg).decode()))
            with urlopen(relay.url,timeout=2) as response:
                self.assertEqual(response.read(),jpeg)
                self.assertEqual(response.headers["Cache-Control"],"no-store")
            with self.assertRaises(HTTPError) as err:
                urlopen(relay.url.split("?")[0]+"?token=bad",timeout=2)
            self.assertEqual(err.exception.code,404)
            relay._stamp -= relay.TTL + 1
            with self.assertRaises(HTTPError) as err:
                urlopen(relay.url,timeout=2)
            self.assertEqual(err.exception.code,503)
        finally:
            relay.close()
        self.assertIsNone(relay.current_frame())
        self.assertFalse(relay._thread.is_alive())

    def test_camera_open_and_close_are_scoped_to_session(self):
        agent = self.agent
        agent.printers = [{"id": 1}]
        page = p.CloudPage()
        page.post_message = Mock()
        self.api.open_camera.return_value = {"token": "demo"}
        page._handle(agent, {"session_id": "new"}, "camera_open", 1)
        self.assertEqual(page.post_message.call_args.args[0]["camera_session_id"], "new")
        page._handle(agent, {"session_id": "old"}, "camera_close", 1)
        self.assertEqual(agent._camera_offer_ticket[4], "new")
        with self.assertRaises(p.CloudError):
            page._handle(agent, {"session_id": "old", "sdp": "demo",
                                "credentials": {"token": "demo"}}, "camera_offer", 1)
        page._handle(agent, {"session_id": "new"}, "camera_close", 1)
        self.assertIsNone(agent._camera_offer_ticket)
        agent._camera_binding = (page, 1, "active", "test")
        agent._camera_sessions = Mock()
        sessions = agent._camera_sessions
        page._handle(agent, {"session_id": "old"}, "camera_close", 1)
        sessions.close.assert_not_called()
        page._handle(agent, {"session_id": "active"}, "camera_close", 1)
        sessions.close.assert_called_once_with("active")
        self.assertIsNone(agent._camera_binding)

    def test_mqtt_nested_print_settings_and_explicit_zero(self):
        agent = self.agent
        agent.mqtt = Mock()
        agent._page = self.page
        agent._mqtt_state(agent.mqtt, 1, {"state": "done", "data": {
            "settings": {"fan_speed_pct": 70, "aux_fan_speed_pct": 45,
                         "box_fan_level": 30, "target_nozzle_temp": 240},
            "fan_speed_pct": 0}})
        status = self.page.post_message.call_args.args[0]["status"]
        self.assertEqual(status["fan_model"], 0)
        self.assertEqual(status["fan_aux"], 45)
        self.assertEqual(status["fan_exhaust"], 30)
        self.assertEqual(status["nozzle_target"], 240)
        self.page.post_message.reset_mock()
        agent._mqtt_state(agent.mqtt, 1, {"state": "pending", "data": {
            "settings": {"fan_speed_pct": 100}}})
        self.page.post_message.assert_not_called()

    def test_kobra_s1_light_command_and_mqtt_confirmation(self):
        agent = self.agent
        agent.printers = [{"id": 1, "model": "Anycubic Kobra S1"}]
        agent.mqtt = Mock()
        agent._page = self.page
        agent.set_light(True, self.page)
        self.api.set_light.assert_called_once_with(1, True, light_type=2)
        self.assertTrue(self.page.post_message.call_args.args[0]["light_command_accepted"])
        agent._mqtt_state(agent.mqtt, 1, {"action": "control", "state": "done",
            "data": {"type": 2, "status": 1, "brightness": 100}})
        self.assertTrue(self.page.post_message.call_args.args[0]["light_report"])
        self.assertIsNone(agent._last_mqtt)
        self.assertTrue(agent._page_status(1, {"device_status": 1}, fetch=False)["light_on"])
        agent.set_light(False, self.page)
        self.api.set_light.assert_called_with(1, False, light_type=2)
        agent._mqtt_state(agent.mqtt, 1, {"action": "query", "state": "done",
            "data": {"lights": [{"type": 1, "status": 1}, {"type": 2, "status": 0}]}})
        self.assertFalse(self.page.post_message.call_args.args[0]["light_report"])
        agent.disconnect_printer()
        self.assertIsNone(agent._reported_light)

    def test_cloud_light_orders(self):
        client = api.CloudApi()
        client.order = Mock()
        client.project_id = Mock(return_value=123)
        client.set_light(1, True, light_type=2)
        client.order.assert_called_once_with(1233, 1, 123,
            data={"type": 2, "status": 1, "brightness": 100})
        client.set_light(1, False, light_type=2)
        client.order.assert_called_with(1233, 1, 123,
            data={"type": 2, "status": 0, "brightness": 0})
        client.query_light(1)
        client.order.assert_called_with(1232, 1, 0)

    def test_light_status_false_strings_and_unknown(self):
        self.assertFalse(p._normalize_status({"light_status": "false"})["light_on"])
        self.assertFalse(p._normalize_status({"light_status": "off"})["light_on"])
        self.assertNotIn("light_on", p._normalize_status({"light_status": "unknown"}))

    def test_native_camera_binding_rejects_stale_session_and_account(self):
        agent=self.agent
        agent._camera_binding=(self.page,1,"sid","test")
        relay=Mock(url="http://127.0.0.1:1234/snapshot?token=test")
        with patch.object(p.orca.printer_agent,"CameraStreamMode",Params(HTTP_SNAPSHOT=4,None_=0),create=True), \
                patch.object(p,"SnapshotRelay",return_value=relay):
            agent.native_camera_toggle(self.page,1,{"session_id":"sid","enabled":True})
            self.assertEqual(agent.get_camera_stream_mode(),4)
            self.assertEqual(agent.get_camera_url(),relay.url)
            agent.native_camera_frame(self.page,{"device_id":1,"session_id":"old","frame":"abc"})
            relay.publish.assert_not_called()
            agent.native_camera_frame(self.page,{"device_id":1,"session_id":"sid","frame":"abc"})
            relay.publish.assert_called_once_with("abc")
            self.state["token"]="changed"
            self.assertEqual(agent.get_camera_url(),"")
            agent.disconnect_printer()
            relay.close.assert_called_once()
            self.assertEqual(agent.get_camera_stream_mode(),0)

    def test_native_filament_pull_fresh_and_account_scoped(self):
        agent = self.agent
        agent.printers = [{"id":1,"model":"Anycubic Kobra S1"}]
        callback = Mock()
        agent.callbacks["local_message"] = callback
        self.api.status.return_value = {"id":1,"device_status":1,"multi_color_box":[
            {"slots":[{"type":"PETG","color":[10,20,30]}]}]}
        with patch.object(p.orca.printer_agent,"FilamentSyncMode",Params(Pull=7),create=True):
            self.assertEqual(agent.get_filament_sync_mode(),7)
            self.assertTrue(agent.fetch_filament_info("1",7))
        self.api.status.assert_called_once_with(1)
        msg = json.loads(callback.call_args.args[1])["print"]
        tray = msg["ams"]["ams"][0]["tray"][0]
        self.assertEqual(tray["tray_type"],"PETG")
        self.assertEqual(tray["tray_info_idx"],"OFYPdQJh")
        self.assertNotIn("tray_slot_placeholder",tray)
        callback.reset_mock()
        def changed(pid):
            self.state["token"]="other"
            return {"id":1,"device_status":1,"multi_color_box":[]}
        self.api.status.side_effect=changed
        self.assertFalse(agent.fetch_filament_info("1",7))
        callback.assert_not_called()

    def test_native_ace_sync_resolves_loaded_generic_materials(self):
        raw={"multi_color_box":[{"slots":[
            {"type":"PETG","color":[33,39,33]},
            {"type":"PETG","color":[33,39,33]},
            {"type":"ABS","color":[255,255,255]},
            {"type":"PLA","status":4,"color":[255,0,0]}]}],
            "external_shelves":{"type":"PETG","color":[0,128,160]}}
        msg=p._build_orca_push_status({"id":1},raw)["print"]
        ams=msg["ams"]
        trays=ams["ams"][0]["tray"]
        self.assertEqual(ams["tray_exist_bits"],"7")
        self.assertEqual([x["tray_info_idx"] for x in trays],
                         ["OFYPdQJh","OFYPdQJh","OFY9muEs",""])
        self.assertEqual([x["tray_color"] for x in trays],
                         ["212721FF","212721FF","FFFFFFFF","00000000"])
        self.assertEqual(["tray_slot_placeholder" in x for x in trays],[False,False,False,True])
        self.assertEqual(msg["vt_tray"]["tray_info_idx"],"OFYPdQJh")

    def test_native_unknown_material_remains_unassigned(self):
        raw={"multi_color_box":[{"slots":[{"type":"CUSTOM","color":[1,2,3]}]}]}
        tray=p._build_orca_push_status({"id":1},raw)["print"]["ams"]["ams"][0]["tray"][0]
        self.assertEqual(tray["tray_type"],"CUSTOM")
        self.assertEqual(tray["tray_color"],"010203FF")
        self.assertEqual(tray["tray_info_idx"],"")
        self.assertIn("tray_slot_placeholder",tray)

    def test_native_filament_pull_clears_explicitly_absent_ace(self):
        agent=self.agent
        agent.printers=[{"id":1}]
        agent.callbacks["local_message"]=Mock()
        self.api.status.return_value={"id":1,"device_status":1,"multi_color_box":[]}
        self.assertTrue(agent.fetch_filament_info("1",None))
        msg=json.loads(agent.callbacks["local_message"].call_args.args[1])["print"]
        self.assertEqual(msg["ams"]["ams_exist_bits"],"0")
        self.api.status.return_value={"id":1,"device_status":2}
        self.assertFalse(agent.fetch_filament_info("1",None))

    def test_native_multicolor_mapping_checks_project_material(self):
        status={"multi_color_box":[{"slots":[{"type":"PETG","color":[10,20,30]},
                                             {"type":"PLA","color":[40,50,60]}]}]}
        params=Params(task_use_ams=True,ams_mapping="[0,1,-1]",
                      ams_mapping_info='[{"ams":0,"filamentType":"PETG"},{"ams":1,"filamentType":"PLA"},{"ams":-1}]')
        _, info=p._build_anycubic_print_options(params,status)
        self.assertEqual([(x["paint_index"],x["ams_index"]) for x in info["ams_box_mapping"]],[(0,0),(1,1)])
        params.ams_mapping_info='[{"ams":0,"filamentType":"PLA"},{"ams":1,"filamentType":"PLA"},{"ams":-1}]'
        with self.assertRaisesRegex(p.CloudError,"material does not match"):
            p._build_anycubic_print_options(params,status)
        params.ams_mapping_info='[{"ams":1,"filamentType":"PETG"},{"ams":1,"filamentType":"PLA"},{"ams":-1}]'
        with self.assertRaisesRegex(p.CloudError,"mapping changed"):
            p._build_anycubic_print_options(params,status)

    def test_native_profile_candidates_require_known_diameter_and_exact_model(self):
        def preset(name, model, nozzle, visible=True):
            return Params(name=name,is_visible=visible,is_external=False,is_project_embedded=False,
                          config_value=lambda key: {"printer_model":model,"nozzle_diameter":nozzle}.get(key))
        items=[None,preset("S1 0.4","Anycubic Kobra S1","0.4"),
               preset("S1 0.25","Anycubic Kobra S1","0.25"),
               preset("Kobra 3","Kobra 3","0.4"),
               preset("Hidden","Kobra S1","0.4",False)]
        collection=Params(size=lambda:len(items),preset=lambda i:items[i])
        self.assertEqual(p._matching_native_profiles(collection,{"model":"Kobra S1","nozzle_diameter":0.4}),["S1 0.4"])
        self.assertEqual(p._matching_native_profiles(collection,{"model":"Kobra S1","nozzle_diameter":0.25}),["S1 0.25"])
        self.assertEqual(p._matching_native_profiles(collection,{"model":"Kobra S1"}),[])
        items.append(preset("Custom S1","Kobra S1","0.4"))
        self.assertEqual(p._matching_native_profiles(collection,{"model":"Kobra S1","nozzle_diameter":0.4}),["S1 0.4","Custom S1"])

    def test_native_profile_report_does_not_invent_nozzle(self):
        text=p._native_profile_report({"model":"Anycubic Kobra S1",
            "external_shelves":{"type":"PETG","color":[10,20,30]}},
            {"printer_model":"Kobra S1","nozzle_diameter":"0.4","filament_type":"PLA"})
        self.assertIn("Model matches",text)
        self.assertIn("Nozzle / Сопло: ? / 0.4",text)
        self.assertIn("Not found / Не найдено: PLA",text)

    def test_lifecycle_snapshot_is_bounded_and_excludes_paths(self):
        self.agent.on_lifecycle_event(Params(name="ProjectOpened"),Params(name="private.3mf",code="Ok"))
        self.agent.on_lifecycle_event(Params(name="ObjectAdded"),Params(name="private"))
        self.assertEqual(self.agent._host_events,{"project":("ProjectOpened","Ok")})

    def test_export_passport_is_read_only_and_bounded(self):
        path=self.path.with_name("cube.gcode")
        original=b"G28\n; filament used [g] = 4.2\n"
        path.write_bytes(original)
        passport=p.build_export_passport(path,"folder/cube.gcode",lambda key: "PETG" if key=="filament_type" else None)
        self.assertEqual(passport["sha256"],p.hashlib.sha256(original).hexdigest())
        self.assertEqual(passport["name"],"cube.gcode")
        win=p.build_export_passport(path,"C:"+chr(92)+"folder"+chr(92)+"cube.gcode",lambda _:None)
        self.assertEqual(win["name"],"cube.gcode")
        self.assertEqual(passport["estimates"]["filament used [g]"],"4.2")
        self.assertEqual(passport["config"],{"filament_type":"PETG"})
        self.assertEqual(path.read_bytes(),original)
        with self.assertRaises(p.CloudError):
            p.build_export_passport(path,"cube",lambda _:None,limit=1)

    def test_missing_material(self):
        with self.assertRaises(p.CloudError):
            p._build_anycubic_print_options(Params(ams_mapping=[0]), None)

    def test_timeout_preserves_login(self):
        self.api.profile.side_effect = p.CloudError("timeout")
        self.agent.refresh_page(self.page)
        self.assertEqual(self.state["token"], "test")
        self.assertTrue(self.page.post_message.call_args.args[0]["error"])

    def test_ace_mapping(self):
        status = {"multi_color_box": [{"slots": [{"type": "PETG", "color": [10, 20, 30]}]}]}
        _, info = p._build_anycubic_print_options(Params(ams_mapping=[0]), status)
        slot = info["ams_box_mapping"][0]
        self.assertEqual(slot["material_type"], "PETG")
        self.assertEqual(slot["ams_color"], [10, 20, 30])

    def test_auth_expiry(self):
        self.api.printers.side_effect = p.AuthError("expired")
        self.agent.refresh_page(self.page)
        self.assertFalse(self.state["token"])
        self.assertFalse(self.page.post_message.call_args.args[0]["auth"])

    def test_recent_telemetry_and_fallback(self):
        self.api.printers.return_value = [{"id": 1}]
        self.api.status.return_value = {"progress": 5}
        p.MqttTelemetry.side_effect = mqtt.MqttTelemetry
        with patch.object(mqtt.MqttTelemetry, "start", lambda client: setattr(client, "thread", Mock())):
            self.agent.refresh_page(self.page)
            self.agent.refresh_page(self.page)
        p.MqttTelemetry.assert_called_once()
        self.agent.mqtt.on_state({"progress": 10})
        self.api.status.reset_mock()
        self.agent._last_http -= 10
        self.agent.poll_status_for_page(self.page, periodic=True)
        self.api.status.assert_not_called()
        self.agent._last_mqtt -= 20
        self.agent.poll_status_for_page(self.page, periodic=True)
        self.api.status.assert_called_once_with(1)
        self.agent._last_mqtt = time.monotonic()
        self.agent._last_http -= 61
        self.agent.poll_status_for_page(self.page, periodic=True)
        self.assertEqual(self.api.status.call_count, 2)

    def test_initial_cloud_refresh_retries_without_selected_device(self):
        agent = self.agent
        agent.selected = 0
        self.state["printer_id"] = 0
        self.api.profile.side_effect = p.CloudError("temporary network failure")
        with patch.object(p.time, "monotonic", return_value=100) as clock:
            agent.refresh_page(self.page)
            self.assertEqual(self.state["token"], "test")
            self.assertTrue(self.page.post_message.call_args.args[0]["refresh_retry"])
            self.assertEqual(agent._refresh_retry_at, 105)
            self.assertEqual(self.page.post_message.call_args.args[0]["retry_after_s"], 5)
            clock.return_value = 104
            agent.refresh_page(self.page, automatic=True)
            self.api.profile.assert_called_once()
            clock.return_value = 105
            agent.refresh_page(self.page, automatic=True)
            self.assertEqual(agent._refresh_retry_at, 115)
            self.assertEqual(self.page.post_message.call_args.args[0]["retry_after_s"], 10)
            self.assertNotIn("message", self.page.post_message.call_args.args[0])
            self.api.profile.side_effect = None
            self.api.printers.return_value = [{"id": 1}]
            self.api.status.return_value = {"device_status": 1}
            clock.return_value = 115
            agent.refresh_page(self.page, automatic=True)
            self.assertEqual(agent.selected, 1)
            self.assertFalse(self.page.post_message.call_args.args[0]["refresh_retry"])
            self.assertEqual(agent._refresh_failures, 0)
            self.assertEqual(agent._refresh_retry_at, 0)
            self.assertEqual(self.api.profile.call_count, 3)
            agent.refresh_page(self.page, automatic=True)
            self.assertEqual(self.api.profile.call_count, 3)

    def test_manual_refresh_bypasses_recovery_delay_and_auth_stops_retry(self):
        agent = self.agent
        self.api.profile.side_effect = p.CloudError("network unavailable")
        with patch.object(p.time, "monotonic", return_value=100):
            agent.refresh_page(self.page)
            self.api.profile.side_effect = p.AuthError("expired")
            agent.refresh_page(self.page)
            self.assertEqual(self.api.profile.call_count, 2)
            self.assertFalse(self.state["token"])
            self.assertFalse(self.page.post_message.call_args.args[0]["refresh_retry"])
            self.assertEqual(agent._refresh_failures, 0)
            agent.refresh_page(self.page, automatic=True)
            self.assertEqual(self.api.profile.call_count, 2)

    def test_stale_refresh_failure_does_not_restart_old_account(self):
        def fail():
            self.state["token"] = "new"
            raise p.CloudError("network unavailable")
        self.api.profile.side_effect = fail
        self.agent.refresh_page(self.page)
        self.assertEqual(self.state["token"], "new")
        self.assertEqual(self.agent._refresh_failures, 0)
        self.page.post_message.assert_not_called()

    def test_http_poll_backoff_and_manual_recovery(self):
        agent = self.agent
        self.api.status.side_effect = p.CloudError("temporary network failure")
        with patch.object(p.time, "monotonic", return_value=100) as clock:
            agent.poll_status_for_page(self.page, periodic=True)
            self.assertEqual(agent._poll_retry_at, 105)
            self.assertEqual(self.page.post_message.call_args.args[0]["poll_retry_after_s"], 5)
            clock.return_value = 101
            agent.poll_status_for_page(self.page, periodic=True)
            self.api.status.assert_called_once()
            clock.return_value = 105
            agent.poll_status_for_page(self.page, periodic=True)
            self.assertEqual(agent._poll_retry_at, 115)
            self.assertEqual(self.page.post_message.call_args.args[0]["poll_retry_after_s"], 10)
            self.assertNotIn("message", self.page.post_message.call_args.args[0])
            self.assertEqual(self.api.status.call_count, 2)
            self.api.status.side_effect = None
            self.api.status.return_value = {"device_status": 1}
            agent.poll_status_for_page(self.page)
            self.assertEqual(agent._poll_failures, 0)
            self.assertEqual(agent._poll_retry_at, 0)
            self.assertEqual(self.page.post_message.call_args.args[0]["poll_retry_after_s"], 0)

    def test_diagnostics_report_is_local_and_excludes_private_data(self):
        agent = self.agent
        self.state["token"] = "PRIVATE_TOKEN"
        self.state["email"] = "private@example.invalid"
        agent.printers = [{"id": 1, "name": "PRIVATE_PRINTER", "cn": "PRIVATE_SERIAL"}]
        agent.mqtt = Mock(state="subscribed")
        agent._last_mqtt = 95
        agent._last_http = 90
        agent._status_cache[1] = (90, {"device_status": 1, "parameter": {"fan_speed_pct": 0},
                                     "project": {"name": "PRIVATE_FILE"}})
        agent._host_events = {"project": ("ProjectOpened", "PRIVATE_PATH")}
        agent._refresh_retry_at = 110
        with patch.object(p.time, "monotonic", return_value=100):
            report = agent.diagnostics_report()
        self.assertIn("Last MQTT telemetry: 5 s", report)
        self.assertIn("Last HTTP status: 10 s", report)
        self.assertIn("Model fan: 0% (10 s old)", report)
        self.assertIn("Discovery retry: 10 s", report)
        for secret in ("PRIVATE_TOKEN", "private@example.invalid", "PRIVATE_PRINTER",
                       "PRIVATE_SERIAL", "PRIVATE_FILE", "PRIVATE_PATH"):
            self.assertNotIn(secret, report)
        self.api.status.assert_not_called()
        self.api.printers.assert_not_called()
        self.api.profile.assert_not_called()

    def test_fan_age_tracks_measurement_not_unrelated_mqtt_packet(self):
        agent = self.agent
        agent.mqtt = Mock()
        agent._page = self.page
        agent._last_http = 90
        agent._status_cache[1] = (90, {"device_status": 1,
            "parameter": {"fan_speed_pct": 20}})
        with patch.object(p.time, "monotonic", return_value=100) as clock:
            agent._mqtt_state(agent.mqtt, 1, {"data": {"fan_speed_pct": 0}})
            self.assertEqual(self.page.post_message.call_args.args[0]["status"]["fan_age_s"]["fan_model"], 0)
            clock.return_value = 160
            agent._mqtt_state(agent.mqtt, 1, {"data": {"curr_nozzle_temp": 210}})
            status = self.page.post_message.call_args.args[0]["status"]
            self.assertEqual(status["fan_model"], 0)
            self.assertEqual(status["fan_age_s"]["fan_model"], 60)
            clock.return_value = 220
            agent._mqtt_state(agent.mqtt, 1, {"data": {"curr_nozzle_temp": 211}})
            status = self.page.post_message.call_args.args[0]["status"]
            self.assertNotIn("fan_model", status)
            self.assertEqual(status["fan_age_s"], {})

    def test_manual_refresh_retains_live_fan_measurements(self):
        agent = self.agent
        self.api.printers.return_value = [{"id": 1, "name": "Printer"}]
        self.api.status.return_value = {"id": 1, "device_status": 1,
            "project": {"task_id": 25, "print_status": 1, "progress": 94}}
        agent._mqtt_fields = {"fan_speed_pct": (92, 35),
                              "aux_fan_speed_pct": (92, 0), "box_fan_level": (92, 0)}
        with patch.object(agent, "_start_mqtt", return_value=True), \
                patch.object(p.time, "monotonic", return_value=100):
            agent.refresh_page(self.page)
            message = self.page.post_message.call_args.args[0]
            status = message["status"]
            self.assertEqual((status["fan_model"], status["fan_aux"], status["fan_exhaust"]),
                             (35, 0, 0))
            self.assertEqual(status["fan_age_s"]["fan_model"], 8)
            self.assertEqual(status["progress"], 94)
            self.assertIn("Model fan: 35% (8 s old)", agent.diagnostics_report())

    def test_http_poll_retains_recent_missing_fans_but_not_expired_values(self):
        agent = self.agent
        self.api.status.return_value = {"device_status": 1, "project": {
            "task_id": 25, "print_status": 1, "progress": 10}}
        agent._mqtt_fields = {"fan_speed_pct": (90, 0), "aux_fan_speed_pct": (90, 45)}
        with patch.object(p.time, "monotonic", return_value=100) as clock:
            agent.poll_status_for_page(self.page)
            status = self.page.post_message.call_args.args[0]["status"]
            self.assertEqual((status["fan_model"], status["fan_aux"]), (0, 45))
            self.assertEqual(status["progress"], 10)
            clock.return_value = 211
            agent.poll_status_for_page(self.page)
            status = self.page.post_message.call_args.args[0]["status"]
            self.assertNotIn("fan_model", status)
            self.assertNotIn("fan_aux", status)
            self.assertEqual(agent._mqtt_fields, {})

    def test_http_explicit_value_replaces_older_mqtt_and_offline_clears(self):
        agent = self.agent
        agent._mqtt_fields = {"fan_speed_pct": (90, 80)}
        with patch.object(p.time, "monotonic", return_value=100):
            self.api.status.return_value = {"device_status": 1, "fan_speed_pct": 0}
            agent.poll_status_for_page(self.page)
            self.assertEqual(self.page.post_message.call_args.args[0]["status"]["fan_model"], 0)
            self.assertNotIn("fan_speed_pct", agent._mqtt_fields)
            self.api.status.return_value = {"device_status": 1}
            agent.poll_status_for_page(self.page)
            self.assertNotIn("fan_model", self.page.post_message.call_args.args[0]["status"])
            agent._mqtt_fields = {"fan_speed_pct": (100, 50)}
            self.api.status.return_value = {"device_status": 2}
            agent.poll_status_for_page(self.page)
            self.assertEqual(agent._mqtt_fields, {})

    def test_new_mqtt_measurement_during_http_wins_over_top_level_alias(self):
        agent = self.agent
        with patch.object(p.time, "monotonic", return_value=100) as clock:
            def response(pid):
                clock.return_value = 101
                agent._mqtt_fields["curr_nozzle_temp"] = (101, 225)
                return {"device_status": 1, "nozzle": 200,
                        "project": {"task_id": 3, "print_status": 1, "progress": 12}}
            self.api.status.side_effect = response
            agent.poll_status_for_page(self.page)
            status = self.page.post_message.call_args.args[0]["status"]
            self.assertEqual(status["nozzle"], 225)
            self.assertEqual(status["progress"], 12)

    def test_periodic_poll_does_not_duplicate_inflight_request(self):
        agent = self.agent
        def status(pid):
            agent.poll_status_for_page(self.page, periodic=True)
            return {"device_status": 1}
        self.api.status.side_effect = status
        agent.poll_status_for_page(self.page)
        self.api.status.assert_called_once_with(1)
        self.assertIsNone(agent._status_poll)

    def test_explicit_poll_supersedes_older_response(self):
        agent = self.agent
        def older(pid):
            self.api.status.side_effect = None
            self.api.status.return_value = {"device_status": 1,
                "parameter": {"curr_nozzle_temp": 220}}
            agent.poll_status_for_page(self.page)
            return {"device_status": 1, "parameter": {"curr_nozzle_temp": 100}}
        self.api.status.side_effect = older
        agent.poll_status_for_page(self.page, periodic=True)
        self.assertEqual(self.api.status.call_count, 2)
        self.assertEqual(agent._status_cache[1][1]["parameter"]["curr_nozzle_temp"], 220)
        self.page.post_message.assert_called_once()
        self.assertIsNone(agent._status_poll)

    def test_poll_rejects_response_after_switching_away_and_back(self):
        agent = self.agent
        def status(pid):
            agent.select(2)
            agent.select(1)
            return {"device_status": 1,
                "project": {"task_id": 1, "print_status": 1, "img": "https://example.com/a.png"}}
        self.api.status.side_effect = status
        with patch.object(p, "project_thumbnail") as fetch:
            agent.poll_status_for_page(self.page)
            fetch.assert_not_called()
        self.assertNotIn(1, agent._status_cache)
        self.page.post_message.assert_not_called()
        self.assertIsNone(agent._status_poll)

    def test_late_thumbnail_does_not_survive_device_switch(self):
        agent = self.agent
        self.api.status.return_value = {"device_status": 1,
            "project": {"task_id": 1, "print_status": 1, "img": "https://example.com/a.png"}}
        def fetch(url):
            agent.select(2)
            return "old-preview"
        with patch.object(p, "project_thumbnail", side_effect=fetch):
            agent.poll_status_for_page(self.page)
        self.assertIsNone(agent._preview)
        self.page.post_message.assert_not_called()

    def test_queued_poll_coalesces(self):
        page = p.CloudPage()
        page.post_message = Mock()
        self.agent._poll_worker = Mock()
        for _ in range(2):
            page.on_message({"action": "poll_status"})
        submit = self.agent._poll_worker.submit
        submit.assert_called_once()
        fn, *args = submit.call_args.args
        self.api.status.return_value = {}
        fn(*args)
        self.assertFalse(self.agent._pending)
        self.api.status.assert_called_once()

    def test_missing_device_does_not_retarget(self):
        self.api.printers.return_value = [{"id": 2}]
        self.agent.refresh_page(self.page)
        self.assertEqual(self.agent.selected, 0)
        self.api.status.assert_not_called()

    def test_storage_roundtrip(self):
        path = self.path.with_name("state.json")
        with patch.object(storage, "STATE_FILE", path), patch.object(storage, "ROOT", path.parent), \
                patch.object(storage, "_volatile_token", ""):
            if sys.platform == "win32":
                path.write_text(json.dumps(self.state))
                self.assertEqual(storage.load_state(), self.state)
                storage.save_state(self.state)
                self.assertNotIn("token", json.loads(path.read_text()))
                self.assertEqual(storage.load_state(), self.state)
            else:
                path.write_text(json.dumps(self.state))
                self.assertEqual(storage.load_state()["token"], "")
                self.assertNotIn("token", json.loads(path.read_text()))
                storage.save_state(self.state)
                self.assertEqual(storage.load_state(), self.state)
                self.assertNotIn("token", json.loads(path.read_text()))
            with patch.object(storage.os, "replace", side_effect=OSError):
                with self.assertRaises(OSError):
                    storage.save_state({})
            self.assertEqual(storage.load_state(), self.state)

    def test_session_cache_returns_copies_and_detects_external_replacement(self):
        path = self.path.with_name("state.json")
        with patch.object(storage, "STATE_FILE", path), patch.object(storage, "ROOT", path.parent), \
                patch.object(storage.sys, "platform", "linux"), patch.object(storage, "_volatile_token", ""), \
                patch.object(storage, "_state_cache", None), patch.object(storage, "_read", wraps=storage._read) as read:
            storage.save_state(self.state)
            first = storage.load_state()
            first["printer_id"] = 99
            self.assertEqual(storage.load_state(), self.state)
            read.assert_called_once_with(path)
            replacement = path.with_suffix(".tmp")
            replacement.write_text(json.dumps({"email": "fake", "printer_id": 2}))
            os.replace(replacement, path)
            self.assertEqual(storage.load_state()["printer_id"], 2)
            self.assertEqual(read.call_count, 2)
            storage.save_state({"token": "", "email": "", "printer_id": 0})
            self.assertEqual(storage.load_state()["token"], "")

    def test_nonwindows_plaintext_session_is_discarded_then_kept_in_memory(self):
        path = self.path.with_name("state.json")
        with patch.object(storage, "STATE_FILE", path), patch.object(storage, "ROOT", path.parent), \
                patch.object(storage.sys, "platform", "darwin"), \
                patch.object(storage, "_volatile_token", ""):
            path.write_text(json.dumps(self.state))
            self.assertEqual(storage.load_state(), {"token": "", "email": "fake", "printer_id": 1})
            self.assertNotIn("token", json.loads(path.read_text()))

            storage.save_state(self.state)
            self.assertEqual(storage.load_state(), self.state)
            self.assertNotIn("token", json.loads(path.read_text()))

    def test_nonwindows_legacy_plaintext_session_is_removed(self):
        root = self.path.with_name("plugin-root")
        legacy = root / "state.json"
        current = root.parent / "anysharik_cloud_data" / "state.json"
        legacy.parent.mkdir(parents=True)
        legacy.write_text(json.dumps(self.state))
        with patch.object(storage, "STATE_FILE", current), patch.object(storage, "ROOT", root), \
                patch.object(storage.sys, "platform", "linux"), \
                patch.object(storage, "_volatile_token", ""):
            self.assertEqual(storage.load_state(), {"token": "", "email": "fake", "printer_id": 1})
            self.assertFalse(legacy.exists())
            self.assertNotIn("token", json.loads(current.read_text()))

    def test_stream_and_cancellation(self):
        path = self.path.with_suffix(".gcode")
        path.write_bytes(b"x" * (2 * 1024 * 1024 + 17))
        for stop in (None, 50, 95):
            client = api.CloudApi()
            client.request = Mock(side_effect=[
                {"data": {"id": 1, "preSignUrl": "https://example.invalid/upload"}},
                {"data": {"id": 2}}, {"data": []}, {"code": 1},
                {"code": 1, "data": [{"id": 3, "printer_id": 1,
                                      "gcode_name": path.stem, "print_status": 5}]},
                {},
            ])
            client.status = Mock(return_value={"id": 1, "device_status": 1, "is_printing": 1})
            progress = []
            sizes = []

            def put(req, **kwargs):
                self.assertEqual(int(req.get_header("Content-length")), path.stat().st_size)
                sizes.extend(len(chunk) for chunk in req.data)
                return io.BytesIO()

            with patch.object(api.urllib.request, "urlopen", put):
                try:
                    client.upload_and_print(1, path, progress=lambda n, _: progress.append(n),
                                            cancel=lambda: bool(stop and progress and progress[-1] >= stop))
                except api.CloudError as exc:
                    self.assertIsNotNone(stop)
                    self.assertIn("cancelled", str(exc))
            actions = [c.args[1].split("/")[-1] for c in client.request.call_args_list]
            self.assertLessEqual(max(sizes), 1024 * 1024)
            if stop:
                self.assertNotIn("sendOrder", actions)
                self.assertEqual(actions[-1], "unlockStorageSpace")
            else:
                self.assertEqual(actions[-3:], ["sendOrder", "getProjects", "unlockStorageSpace"])
                self.assertEqual(sum(sizes), path.stat().st_size)
                self.assertEqual(progress[-1], 100)
                order = next(call.args[2] for call in client.request.call_args_list
                             if call.args[1].endswith("sendOrder"))
                self.assertEqual(order["data"]["is_delete_file"], 0)
                self.assertEqual(order["data"]["template_id"], 0)

    def test_printer_rejection_is_reported_after_cloud_accepts_order(self):
        path = self.path.with_suffix(".gcode")
        path.write_bytes(b"gcode")
        client = api.CloudApi()
        client.status = Mock(return_value={"id": 1, "device_status": 1, "is_printing": 1})
        client.request = Mock(side_effect=[
            {"data": {"id": 1, "preSignUrl": "https://example.invalid/upload"}},
            {"data": {"id": 2}}, {"data": []}, {"code": 1},
            {"code": 1, "data": [{"id": 3, "printer_id": 1, "gcode_name": path.stem,
                                   "print_status": 3, "reason": 10537}]},
            {},
        ])
        with patch.object(api.urllib.request, "urlopen", return_value=io.BytesIO()):
            with self.assertRaisesRegex(api.CloudError, "nozzle size mismatch"):
                client.upload_and_print(1, path)
        unlock = client.request.call_args_list[-1].args[2]
        self.assertEqual(unlock["is_delete_cos"], 0)

    def test_print_upload_requires_an_idle_printer(self):
        path = self.path.with_suffix(".gcode")
        path.write_bytes(b"gcode")
        client = api.CloudApi()
        client.status = Mock(return_value={"id": 1, "device_status": 1, "is_printing": 2})
        client.request = Mock()
        with self.assertRaisesRegex(api.CloudError, "online and idle"):
            client.upload_and_print(1, path)
        client.request.assert_not_called()

    def test_print_ack_matches_decimal_filename_without_extension(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"data": [{
            "id": 12345, "printer_id": 1,
            "gcode_name": "0.6OrcaCube_v2_PETG_28m38s", "print_status": 6,
        }]})
        job = client._wait_for_print(1, Path("0.6OrcaCube_v2_PETG_28m38s.gcode"))
        self.assertEqual(job["id"], 12345)
        self.assertEqual(job["print_status"], 6)
        client.request.assert_called_once()

    def test_print_ack_ignores_previous_and_unidentified_jobs(self):
        client = api.CloudApi()
        old = {"id": 12, "printer_id": 1, "gcode_name": "job", "print_status": 2}
        nameless = {"id": 13, "printer_id": 1, "print_status": 1}
        new = {"id": 14, "printer_id": 1, "gcode_name": "job.gcode", "print_status": 1}
        client.request = Mock(side_effect=[
            {"data": [old, nameless, dict(new, id=None)]},
            {"data": [old, new]},
        ])
        with patch.object(api.time, "sleep"):
            self.assertEqual(client._wait_for_print(1, "job.gcode", {"12"}), new)
        self.assertEqual(client.request.call_count, 2)

    def test_upload_preserves_file_when_order_response_is_lost(self):
        path = self.path.with_suffix(".gcode")
        path.write_bytes(b"gcode")
        client = api.CloudApi()
        client.status = Mock(return_value={"id": 1, "device_status": 1, "is_printing": 1})
        client.request = Mock(side_effect=[
            {"data": {"id": 1, "preSignUrl": "https://example.invalid/upload"}},
            {"data": {"id": 2}}, {"data": []}, api.CloudError("connection lost"), {},
        ])
        with patch.object(api.urllib.request, "urlopen", return_value=io.BytesIO()):
            with self.assertRaisesRegex(api.CloudError, "connection lost"):
                client.upload_and_print(1, path)
        self.assertEqual(client.request.call_args.args[2]["is_delete_cos"], 0)

    def test_parallel_upload_to_same_printer_is_rejected(self):
        params = Params(filename=self.path, plate_index=1, dev_id="1")
        def upload(*args, **kwargs):
            self.assertEqual(self.agent.start_print(params, None, None, None), -1)
        self.api.upload_and_print.side_effect = upload
        self.assertEqual(self.agent.start_print(params, None, None, None), 0)
        self.api.upload_and_print.assert_called_once()
        self.assertFalse(self.agent._sending_printers)

    def test_http_job_lifecycle_survives_concurrent_mqtt_update(self):
        agent = self.agent
        agent.mqtt = Mock()
        agent._status_cache[1] = (0, {"device_status": 1,
                                     "project": {"task_id": 12, "print_status": 1, "progress": 90}})
        def status(pid):
            agent._mqtt_state(agent.mqtt, pid, {"curr_nozzle_temp": 215, "progress": 95})
            return {"device_status": 1, "parameter": {"curr_nozzle_temp": 200},
                    "project": {"task_id": 13, "print_status": 9, "progress": 0}}
        self.api.status.side_effect = status
        agent.poll_status_for_page(self.page)
        snapshot = agent._status_cache[1][1]
        self.assertEqual(snapshot["project"]["task_id"], 13)
        self.assertEqual(snapshot["project"]["progress"], 0)
        self.assertEqual(snapshot["parameter"]["curr_nozzle_temp"], 215)
        self.assertEqual(self.page.post_message.call_args.args[0]["status"]["state"], "Preparing")

    def test_history_has_separate_scroll_and_page_filters(self):
        html = p.CloudPage().get_ui()
        self.assertIn('id="history-scroll"', html)
        self.assertIn('id="history-search"', html)
        self.assertIn('id="history-printer"', html)
        self.assertIn('id="history-state-filter"', html)
        self.assertIn('Filters apply to the current page.', html)
        self.assertIn('position:sticky; top:0;', html)
        self.assertIn('min(82vh,840px)', html)

    def test_history_file_lookup_and_date_sort_controls(self):
        html = p.CloudPage().get_ui()
        self.assertIn('Find in cloud', html)
        self.assertIn('openHistoryModal("files", name)', html)
        self.assertIn('id="history-clear"', html)
        self.assertIn('Newest first', html)
        self.assertIn('Oldest first', html)
        self.assertIn('historySortTime', html)

    def test_history_search_matches_display_names_and_keeps_repeated_jobs(self):
        client = api.CloudApi()
        job = {"name":"Куб-job-abcd1234.gcode","printer_id":"1","created":"1","state":"Completed"}
        client.print_history = Mock(side_effect=[
            {"entries":[{"name":"other.gcode"}],"has_more":True},
            {"entries":[job,dict(job,created="2")],"has_more":False}])
        normalize = lambda name: p._normalize_status({"project":{"name":name}})["file"]
        result = client.search_print_history("куб",lambda:True,normalize)
        self.assertEqual([x["created"] for x in result["entries"]],["1","2"])
        self.assertFalse(result["search_limited"])
        self.assertEqual(client.print_history.call_count,2)

    def test_history_search_limits_and_cancellation(self):
        client = api.CloudApi()
        client.print_history = Mock(return_value={"entries":[],"has_more":True})
        with patch.object(api.time,"monotonic",return_value=0):
            self.assertTrue(client.search_print_history("cube",lambda:True,str)["search_limited"])
        self.assertEqual(client.print_history.call_count,50)
        client.print_history.reset_mock()
        with self.assertRaises(p.CloudError):
            client.search_print_history("cube",lambda:False,str)
        client.print_history.assert_not_called()
        with self.assertRaises(p.CloudError):
            client.search_print_history(" ",lambda:True,str)

    def test_history_search_agent_normalizes_and_rejects_stale_account(self):
        self.agent.printers = [{"id":1,"name":"Kobra S1"}]
        job = {"name":"cube-job-abcd1234.gcode","printer_id":"1","created":"","state":"Completed"}
        self.api.search_print_history.return_value = {"page":1,"entries":[dict(job)],
            "has_more":False,"search_limited":False}
        self.agent.load_print_history(self.page,1,35,"test",query="cube")
        args = self.api.search_print_history.call_args.args
        self.assertEqual(args[0],"cube")
        self.assertEqual(args[2](job["name"]),"cube")
        message = self.page.post_message.call_args.args[0]
        self.assertEqual(message["history"]["entries"][0]["printer"],"Kobra S1")
        self.assertEqual(message["history"]["entries"][0]["name"],"cube")
        self.page.post_message.reset_mock()
        self.api.search_print_history.side_effect = lambda *args: self.state.update(token="new") or {"entries":[]}
        self.agent.load_print_history(self.page,1,36,"test",query="cube")
        self.page.post_message.assert_not_called()

    def test_history_search_ui_exposes_both_collection_modes(self):
        html = p.CloudPage().get_ui()
        self.assertIn("Search all print history",html)
        self.assertIn("function searchAllCollections()",html)
        self.assertIn("Search results across print history pages",html)

    def test_cloud_search_matches_later_pages_and_keeps_source(self):
        client = api.CloudApi()
        client.cloud_files = Mock(side_effect=[
            {"entries":[{"name":"other.gcode"}],"has_more":True},
            {"entries":[{"name":"Куб.gcode","_file_id":42}],"has_more":True},
            {"entries":[{"name":"Куб.gcode","_file_id":42},{"name":"Куб2.gcode","_file_id":43}],"has_more":False}])
        result = client.search_cloud_files("куб",lambda:True)
        self.assertEqual([x["_source_page"] for x in result["entries"]],[2,3])
        self.assertFalse(result["search_limited"])
        self.assertEqual(client.cloud_files.call_count,3)

    def test_cloud_search_limits_and_cancellation(self):
        client = api.CloudApi()
        client.cloud_files = Mock(return_value={"entries":[],"has_more":True})
        with patch.object(api.time,"monotonic",return_value=0):
            self.assertTrue(client.search_cloud_files("cube",lambda:True)["search_limited"])
        self.assertEqual(client.cloud_files.call_count,50)
        client.cloud_files.reset_mock()
        with self.assertRaises(p.CloudError):
            client.search_cloud_files("cube",lambda:False)
        client.cloud_files.assert_not_called()

    def test_cloud_search_delete_rechecks_original_page(self):
        self.api.search_cloud_files.return_value = {"page":1,"entries":[
            {"name":"cube.gcode","_file_id":42,"_source_page":3}],"has_more":False,"search_limited":False}
        self.api.cloud_storage.return_value = None
        self.agent.load_print_history(self.page,1,35,"test",collection="files",query="cube")
        message = self.page.post_message.call_args_list[0].args[0]
        self.assertNotIn("_source_page",message["history"]["entries"][0])
        self.api.cloud_files.return_value = {"entries":[{"name":"cube.gcode","_file_id":42}]}
        self.agent.delete_listed_file(self.page,35,0,"test",True)
        self.api.cloud_files.assert_called_once_with(3)
        self.api.delete_cloud_file.assert_called_once_with(42)

    def test_cloud_search_cancelled_before_worker_starts(self):
        marker = (self.page,35)
        self.agent._collection_requested = marker
        self.agent.cancel_file_previews(self.page,35)
        self.agent.load_print_history(self.page,1,35,"test",collection="files",query="cube",requested=marker)
        self.api.search_cloud_files.assert_not_called()

    def test_cloud_files_read_only_pagination(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"data": [{"old_filename": "model.gcode",
            "filename": "stored-key", "size": "4096", "time": 1760000000,
            "file_extension": "gcode", "url": "https://example.invalid/private"}]})
        result = client.cloud_files(2)
        client.request.assert_called_once_with("POST", "/work/index/files", {"page": 2, "limit": 20})
        self.assertEqual(result, {"page": 2, "has_more": False, "entries": [
            {"name": "model.gcode", "size": 4096, "created": "1760000000", "format": "gcode"}]})
        with self.assertRaises(p.CloudError):
            client.cloud_files(0)
        client.request.return_value = {"data": None}
        with self.assertRaises(p.CloudError):
            client.cloud_files()

    def test_cloud_storage_and_optional_file_details(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"data": {"used_bytes": "100", "total_bytes": 1000}})
        self.assertEqual(client.cloud_storage(), {"used": 100, "total": 1000})
        client.request.assert_called_once_with("POST", "/work/index/getUserStore", {})
        client.request.return_value = {"data": {"used_bytes": -1, "total_bytes": 0}}
        with self.assertRaises(p.CloudError):
            client.cloud_storage()
        client.request.return_value = {"data": [{"old_filename": "model.gcode", "size": 20,
            "estimate": "90", "material_name": "PETG", "layer_height": "0.2",
            "supplies_usage": "1234", "size_x": 2, "size_y": "NaN", "size_z": 4}]}
        result = client.cloud_files()
        self.assertEqual(result["entries"][0]["details"], {"seconds": 90, "material": "PETG",
            "layer_mm": 0.2, "filament_mm": 1234.0, "x_mm": 2.0, "z_mm": 4.0})

    def test_cloud_file_missing_metadata_and_internal_preview(self):
        client = api.CloudApi()
        url = "https://cloud-slice-prod.s3.us-east-2.amazonaws.com/model.png?signature=private"
        client.request = Mock(return_value={"data": [{"old_filename": "model.gcode", "size": 0,
            "estimate": 0, "layer_height": 0, "supplies_usage": 0, "size_x": 0,
            "size_y": 0, "size_z": 0, "thumbnail": url}]})
        entry = client.cloud_files()["entries"][0]
        self.assertNotIn("details", entry)
        self.assertEqual(entry["size"], 0)
        self.assertEqual(entry["_preview_url"], url)

    def test_file_preview_is_separate_and_account_scoped(self):
        agent = self.agent
        agent._file_preview_worker = Mock()
        url = "https://cloud-slice-prod.s3.us-east-2.amazonaws.com/model.png?signature=private"
        self.api.cloud_files.return_value = {"page": 2, "entries": [
            {"name": "model.gcode", "_preview_url": url}], "has_more": False}
        agent.load_print_history(self.page, 2, 35, "test", collection="files")
        self.assertNotIn("_preview_url", self.page.post_message.call_args.args[0]["history"]["entries"][0])
        fn, marker, token, urls = agent._file_preview_worker.submit.call_args.args
        with patch.object(p, "project_thumbnail", return_value="data:image/png;base64,abc") as fetch:
            fn(marker, token, urls)
            fetch.assert_called_once_with(url)
            self.assertEqual(self.page.post_message.call_args.args[0], {
                "file_preview_request": 35, "file_preview_index": 0, "file_preview": "data:image/png;base64,abc"})
            agent.cancel_file_previews(self.page, 35)
            fn(marker, token, urls)
            fetch.assert_called_once()

    def test_file_preview_groups_exact_urls_only_within_request(self):
        agent = self.agent
        marker = (self.page, 35)
        agent._file_preview_marker = marker
        url = "https://cloud-slice-prod.s3.us-east-2.amazonaws.com/model.png"
        urls = [(0,url+"?a"),(1,url+"?b"),(2,url+"?a"),(3,url+"?b")]
        with patch.object(p,"project_thumbnail",side_effect=["data:image/png;base64,abc",""]) as fetch:
            agent._load_file_previews(marker,"test",urls)
            self.assertEqual(fetch.call_count,2)
            self.assertEqual([x.args[0]["file_preview_index"] for x in self.page.post_message.call_args_list],[0,2])
        self.page.post_message.reset_mock()
        with patch.object(p,"project_thumbnail",return_value="data:image/png;base64,abc") as fetch:
            agent._load_file_previews(marker,"test",[(0,url+"?a")])
            fetch.assert_called_once_with(url+"?a")

    def test_file_preview_stops_group_delivery_after_cancel(self):
        agent = self.agent
        marker = (self.page,35)
        agent._file_preview_marker = marker
        self.page.post_message.side_effect = lambda _: agent.cancel_file_previews(self.page,35)
        with patch.object(p,"project_thumbnail",return_value="data:image/png;base64,abc") as fetch:
            agent._load_file_previews(marker,"test",[(0,"url"),(1,"url"),(2,"other")])
            fetch.assert_called_once_with("url")
        self.page.post_message.assert_called_once()

    def test_telemetry_ui_preserves_unchanged_control_markup(self):
        html = p.CloudPage().get_ui()
        self.assertIn("const stableMarkup = new WeakMap()", html)
        self.assertIn("setStableMarkup(list, app.printers.map", html)
        self.assertIn("setStableMarkup(tray, app.slots.map", html)
        self.assertIn("if (!d.status) renderMaterials()", html)

    def test_temperature_history_uses_fixed_buckets_and_one_observer(self):
        html = p.CloudPage().get_ui()
        self.assertIn("let TEMPERATURE_SAMPLE_LIMIT = Number(panelPrefs.chart)*60+1", html)
        self.assertIn("function recordTemperature(at, nozzle, bed)", html)
        self.assertIn("function scheduleTemperaturePlot()", html)
        self.assertEqual(html.count("new ResizeObserver("), 1)
        self.assertIn("ctx.clearRect(0,0,w,h)", html)

    @unittest.skipUnless(shutil.which("node"), "Node.js required for graph regression")
    def test_temperature_history_bridges_normal_gaps_but_not_outages(self):
        html = p.CloudPage().get_ui()
        start = html.index("const samples = [];")
        end = html.index("let temperatureFrame", start)
        script = "const panelPrefs = {chart: 10};\n" + html[start:end] + """
const assert = require("node:assert/strict");
recordTemperature(1000,244,75);
recordTemperature(1500,null,76);
assert.deepEqual(samples[0], {at:1500,nozzle:244,bed:76});
recordTemperature(11000,null,75);
recordTemperature(61000,245,75);
assert.deepEqual(temperatureSegments(samples,"nozzle").map(s=>s.map(p=>p.at)), [[1500,61000]]);
assert.equal(temperatureSegments(samples,"bed").length,1);
recordTemperature(137000,240,74);
assert.equal(temperatureSegments(samples,"nozzle").length,2);
markTemperatureOffline(138000);
recordTemperature(139000,241,75);
assert.equal(temperatureSegments(samples,"nozzle").length,3);
assert.equal(temperatureSegments(samples,"bed").length,3);
assert.equal(TEMPERATURE_LIVE_GAP_MS,20000);
assert.equal(TEMPERATURE_BRIDGE_MS,75000);
"""
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ctx.setLineDash(point.at-prev.at > TEMPERATURE_LIVE_GAP_MS", html)

    def test_collection_search_exit_and_scope_controls(self):
        html = p.CloudPage().get_ui()
        self.assertIn('id="history-search-exit"',html)
        self.assertIn('function exitCollectionSearch()',html)
        self.assertIn('requestHistory(1,"");',html)
        self.assertIn('Active search',html)
        self.assertIn('Run a new search to look beyond these results.',html)
        self.assertIn('img.decoding = "async"',html)

    def test_cloud_upload_stages_chunks_without_starting_print(self):
        agent = self.agent
        self.api.cloud_files.return_value = {"page": 2, "entries": [], "has_more": False}
        agent.load_print_history(self.page, 2, 35, "test", collection="files")
        data = {"request_id": 35, "name": "cube.gcode", "size": 6}
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA_DIR", Path(tmp)):
            agent.cloud_upload_message(self.page, "upload_begin", data, "test")
            self.assertEqual(self.page.post_message.call_args.args[0]["upload_offset"], 0)
            agent.cloud_upload_message(self.page, "upload_chunk", {"request_id": 35,
                "offset": 0, "chunk": "RzI4Cg=="}, "test")
            agent.cloud_upload_message(self.page, "upload_chunk", {"request_id": 35,
                "offset": 4, "chunk": "RzE="}, "test")
            def upload(printer, path, **kwargs):
                self.assertEqual(printer, 0)
                self.assertFalse(kwargs["start"])
                self.assertEqual(path.name, "cube.gcode")
                self.assertEqual(path.read_bytes(), b"G28\nG1")
            self.api.upload_and_print.side_effect = upload
            agent.cloud_upload_message(self.page, "upload_finish", {"request_id": 35}, "test")
            self.api.upload_and_print.assert_called_once()
            self.assertTrue(self.page.post_message.call_args.args[0]["upload_done"])
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_cloud_upload_rejects_path_and_partial_file(self):
        agent = self.agent
        self.api.cloud_files.return_value = {"page": 2, "entries": [], "has_more": False}
        agent.load_print_history(self.page, 2, 35, "test", collection="files")
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, "DATA_DIR", Path(tmp)):
            agent.cloud_upload_message(self.page, "upload_begin",
                {"request_id": 35, "name": "../cube.gcode", "size": 6}, "test")
            self.assertFalse(self.page.post_message.call_args.args[0]["upload_done"])
            agent.cloud_upload_message(self.page, "upload_begin",
                {"request_id": 35, "name": "cube.gcode", "size": 6}, "test")
            agent.cloud_upload_message(self.page, "upload_finish", {"request_id": 35}, "test")
            self.assertFalse(self.page.post_message.call_args.args[0]["upload_done"])
            self.assertEqual(list(Path(tmp).iterdir()), [])
            self.api.upload_and_print.assert_not_called()

    def test_cloud_print_uses_existing_file_and_preserves_it(self):
        client = api.CloudApi()
        client.status = Mock(return_value={"id":1,"device_status":1,"is_printing":1})
        client.request = Mock(side_effect=[{"data":[{"id":7,"printer_id":1}]}, {"code":1}])
        client._wait_for_print = Mock(return_value={"id":8})
        self.assertEqual(client.start_cloud_file(1,42,"cube.gcode",lambda _: ({},None),lambda:True),{"id":8})
        order = client.request.call_args.args[2]
        self.assertEqual(order["data"]["file_id"],42)
        self.assertEqual(order["data"]["is_delete_file"],0)
        client._wait_for_print.assert_called_once_with(1,"cube.gcode",{"7"})

    def test_cloud_upload_extracts_single_plate_without_archive_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "Куб.gcode.3mf"
            with zipfile.ZipFile(src, "w") as archive:
                archive.writestr("Metadata/plate_1.gcode", b"G28\nG1")
            dest = p.extract_cloud_upload(src, 64)
            self.assertEqual(dest.name, "Куб.gcode")
            self.assertEqual(dest.read_bytes(), b"G28\nG1")
            dest.unlink()
            with self.assertRaises(p.CloudError):
                p.extract_cloud_upload(src, 2)
            with zipfile.ZipFile(src, "a") as archive:
                archive.writestr("Metadata/plate_2.gcode", b"G1")
            with self.assertRaises(p.CloudError):
                p.extract_cloud_upload(src, 64)

    def test_plate_extraction_cancel_removes_partial_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cube.gcode.3mf"
            payload = b"G" * (2 * 1024 * 1024)
            with zipfile.ZipFile(src, "w") as archive:
                archive.writestr("Metadata/plate_1.gcode", payload)
            for extract in (lambda cancel: p.extract_cloud_upload(src, len(payload), cancel),
                            lambda cancel: p.extract_gcode(src, 1, cancel)):
                calls = iter((False, False, True))
                with patch.object(tempfile, "tempdir", tmp):
                    with self.assertRaisesRegex(p.CloudError, "Upload cancelled"):
                        extract(lambda: next(calls))
                self.assertEqual(list(Path(tmp).iterdir()), [src])

    def test_plate_extraction_preserves_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cube.gcode.3mf"
            target = src.with_suffix("")
            target.write_bytes(b"existing")
            with zipfile.ZipFile(src, "w") as archive:
                archive.writestr("Metadata/plate_1.gcode", b"G28")
            with self.assertRaises(FileExistsError):
                p.extract_cloud_upload(src, 64)
            self.assertEqual(target.read_bytes(), b"existing")

    def test_plate_extraction_corrupt_crc_cleans_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cube.gcode.3mf"
            payload = b"G28\nG1 X123"
            with zipfile.ZipFile(src, "w") as archive:
                archive.writestr("Metadata/plate_1.gcode", payload)
            raw = src.read_bytes()
            self.assertIn(payload, raw)
            src.write_bytes(raw.replace(payload, b"X" + payload[1:], 1))
            for extract in (lambda: p.extract_cloud_upload(src, 64),
                            lambda: p.extract_gcode(src, 1)):
                with patch.object(tempfile, "tempdir", tmp):
                    with self.assertRaisesRegex(p.CloudError, "Invalid sliced 3MF"):
                        extract()
                self.assertEqual(list(Path(tmp).iterdir()), [src])

    def test_cloud_upload_sliced_3mf_integration(self):
        agent = self.agent
        self.api.cloud_files.return_value = {"page":2,"entries":[],"has_more":False}
        agent.load_print_history(self.page,2,35,"test",collection="files")
        data = io.BytesIO()
        with zipfile.ZipFile(data,"w") as archive:
            archive.writestr("Metadata/plate_1.gcode",b"G28\nG1")
        raw = data.getvalue()
        with tempfile.TemporaryDirectory() as tmp, patch.object(p,"DATA_DIR",Path(tmp)):
            agent.cloud_upload_message(self.page,"upload_begin",
                {"request_id":35,"name":"cube.gcode.3mf","size":len(raw)},"test")
            agent.cloud_upload_message(self.page,"upload_chunk",
                {"request_id":35,"offset":0,"chunk":base64.b64encode(raw).decode()},"test")
            def upload(printer,path,**kwargs):
                self.assertEqual(printer,0)
                self.assertFalse(kwargs["start"])
                self.assertEqual(path.name,"cube.gcode")
                self.assertEqual(path.read_bytes(),b"G28\nG1")
            self.api.upload_and_print.side_effect = upload
            agent.cloud_upload_message(self.page,"upload_finish",{"request_id":35},"test")
            self.api.upload_and_print.assert_called_once()
            self.assertTrue(self.page.post_message.call_args.args[0]["upload_done"])
            self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_cloud_print_sources_exclude_empty_slots_and_allow_external(self):
        agent = self.agent
        status = {"id":1,"model":"Anycubic Kobra S1",
                  "external_shelves":{"type":"PETG","color":[10,20,30]},
                  "multi_color_box":[{"slots":[{"type":"PLA","color":[10,20,30]},
                     {"type":"PETG","status":4,"color":[10,20,30]}]}]}
        sources = agent._cloud_material_sources(status)
        self.assertEqual([(s["slot"],s["material"]) for s in sources],[(-1,"PETG"),(0,"PLA")])
        agent.printers = [{"id":1,"model":"Anycubic Kobra S1"}]
        self.api.cloud_files.return_value = {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42}],"has_more":False}
        agent.load_print_history(self.page,2,35,"test",collection="files")
        self.api._require_idle_printer.return_value = status
        agent.cloud_print_sources(self.page,35,7,1,"test")
        self.assertEqual(self.page.post_message.call_args.args[0]["sources"],sources)
        self.api._require_idle_printer.assert_called_once_with(1)
        agent.cancel_file_previews(self.page,35)
        agent.cloud_print_sources(self.page,35,8,1,"test")
        self.api._require_idle_printer.assert_called_once()

    def test_cloud_print_checks_live_ace_material(self):
        agent = self.agent
        agent.printers = [{"id":1,"model":"Anycubic Kobra S1"}]
        self.api.cloud_files.side_effect = lambda _: {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42,"details":{"material":"PETG"}}],"has_more":False}
        agent.load_print_history(self.page,2,35,"test",collection="files")
        def start(printer, file_id, name, prepare, current):
            self.assertTrue(current())
            self.assertEqual((printer,file_id,name),(1,42,"cube.gcode"))
            status = {"id":1,"model":"Anycubic Kobra S1","multi_color_box":[
                {"slots":[{"type":"PLA","color":[10,20,30]}]}]}
            with self.assertRaisesRegex(p.CloudError,"material does not match"):
                prepare(status)
            status["multi_color_box"][0]["slots"][0]["type"]="PETG"
            _, ams = prepare(status)
            self.assertEqual(ams["ams_box_mapping"][0]["material_type"],"PETG")
            self.assertEqual(ams["ams_box_mapping"][0]["ams_index"],0)
        self.api.start_cloud_file.side_effect = start
        agent.print_listed_file(self.page,35,0,"test",1,0,True)
        self.api.start_cloud_file.assert_called_once()
        self.assertTrue(self.page.post_message.call_args.args[0]["file_print_ok"])
        self.assertFalse(agent._sending_printers)

    def test_cloud_print_options_pass_through_existing_order_builder(self):
        agent = self.agent
        agent.printers = [{"id":1,"model":"Anycubic Kobra S1"}]
        self.api.cloud_files.side_effect = lambda _: {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42,"details":{"material":"PETG"}}],"has_more":False}
        agent.load_print_history(self.page,2,35,"test",collection="files")
        def start(printer, file_id, name, prepare, current):
            status = {"id":1,"model":"Anycubic Kobra S1",
                      "external_shelves":{"type":"PETG","color":[10,20,30]}}
            for _ in range(2):
                settings, ams = prepare(status)
                self.assertEqual(settings, {"ai_detect":0,"camera_timelapse":1,
                                 "auto_leveling":1,"flow_calibration":0})
                self.assertIsNone(ams)
            status["external_shelves"]["type"] = "PLA"
            with self.assertRaisesRegex(p.CloudError,"material does not match"):
                prepare(status)
        self.api.start_cloud_file.side_effect = start
        agent.print_listed_file(self.page,35,0,"test",1,-1,True,
            {"bed_leveling":True,"flow_calibration":False,"timelapse":True})
        self.api.start_cloud_file.assert_called_once()
        self.assertTrue(self.page.post_message.call_args.args[0]["file_print_ok"])

    def test_cloud_print_rejects_untrusted_options(self):
        agent = self.agent
        agent.printers = [{"id":1,"model":"Anycubic Kobra S1"}]
        self.api.cloud_files.return_value = {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42}],"has_more":False}
        agent.load_print_history(self.page,2,35,"test",collection="files")
        for options in ([], {"bed_leveling":1}, {"timelapse":"false"}, {"ai_detect":True}):
            agent.print_listed_file(self.page,35,0,"test",1,-1,True,options)
            self.assertFalse(self.page.post_message.call_args.args[0]["file_print_ok"])
        self.api.start_cloud_file.assert_not_called()
        self.assertFalse(agent._sending_printers)
        self.assertIn(0, agent._file_snapshot[4])

    def test_cloud_print_form_keeps_state_and_requires_reconfirmation(self):
        html = p.CloudPage().get_ui()
        self.assertIn("newCloudPrintForm(index)",html)
        self.assertIn("app.filePrint !== form",html)
        self.assertIn("form.options[key]=toggle.checked;form.confirmed=false",html)
        self.assertIn("source.onchange = ()=>{form.slot=source.value;form.confirmed=false",html)
        self.assertIn("confirmed:true,options",html)

    def test_cloud_print_requires_confirmation_and_rechecks_account(self):
        agent = self.agent
        agent.printers = [{"id":1,"model":"Anycubic Kobra S1"}]
        self.api.cloud_files.side_effect = lambda _: {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42}],"has_more":False}
        agent.load_print_history(self.page,2,35,"test",collection="files")
        agent.print_listed_file(self.page,35,0,"test",1,-1,False)
        self.api.start_cloud_file.assert_not_called()
        def changed(_):
            self.state["token"]="new"
            return {"entries":[{"name":"cube.gcode","_file_id":42}]}
        self.api.cloud_files.side_effect = changed
        agent.print_listed_file(self.page,35,0,"test",1,-1,True)
        self.api.start_cloud_file.assert_not_called()
        self.assertFalse(agent._sending_printers)

    def test_delete_blocker_checks_all_printers(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"data":[{"id":1},{"id":2}]})
        idle = {"id":1,"device_status":1,"is_printing":1}
        active = {"id":2,"device_status":1,"is_printing":2,
                  "project":{"print_status":9,"name":"cube.GCODE"}}
        client.status = Mock(side_effect=[idle,active])
        self.assertIn("active print", client.cloud_file_delete_blocker(42,"Cube.gcode"))
        self.assertEqual([c.args[0] for c in client.status.call_args_list],["1","2"])
        client.status.side_effect = [idle,dict(active,project={"print_status":1,"name":"other","file_id":"42"})]
        self.assertIn("active print", client.cloud_file_delete_blocker(42,"Cube.gcode"))
        client.status.side_effect = [idle,dict(active,project={"print_status":1,"name":"other"})]
        self.assertIsNone(client.cloud_file_delete_blocker(42,"Cube.gcode"))

    def test_delete_blocker_rejects_unknown_printer_state(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"data":[{"id":1}]})
        for status in ({}, {"id":2}, {"id":1,"device_status":2},
                       {"id":1,"device_status":1,"is_printing":2},
                       {"id":1,"device_status":1,"project":{"print_status":1}},
                       {"id":1,"device_status":1,"project":{"print_status":99,"name":"other"}}):
            client.status = Mock(return_value=status)
            self.assertIn("Cannot verify",client.cloud_file_delete_blocker(42,"cube.gcode"))
        client.status.return_value = {"id":1,"device_status":1,"is_printing":1}
        self.assertIsNone(client.cloud_file_delete_blocker(42,"cube.gcode"))

    def test_cloud_delete_is_blocked_by_active_print(self):
        self.api.cloud_files.side_effect = lambda _: {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42}],"has_more":False}
        self.agent.load_print_history(self.page,2,35,"test",collection="files")
        self.api.cloud_file_delete_blocker.return_value = "This file is used by an active print. File deletion blocked."
        self.agent.delete_listed_file(self.page,35,0,"test",True)
        self.api.cloud_file_delete_blocker.assert_called_once_with(42,"cube.gcode")
        self.api.delete_cloud_file.assert_not_called()
        self.assertFalse(self.page.post_message.call_args.args[0]["file_delete_ok"])
        self.assertFalse(self.agent._cloud_delete_in_progress)

    def test_cloud_delete_rejects_concurrent_submission(self):
        self.api.cloud_files.return_value = {"page":2,"entries":[
            {"name":"cube.gcode","_file_id":42}],"has_more":False}
        self.agent.load_print_history(self.page,2,35,"test",collection="files")
        self.agent._sending_printers.add(1)
        self.agent.delete_listed_file(self.page,35,0,"test",True)
        self.api.delete_cloud_file.assert_not_called()
        self.api.cloud_file_delete_blocker.assert_not_called()

    def test_history_preview_uses_existing_background_loader(self):
        client = api.CloudApi()
        url = "https://cloud-slice-prod.s3.us-east-2.amazonaws.com/cube.png?signature=private"
        client.request = Mock(return_value={"data":[{"gcode_name":"cube","img":url,"printer_id":1,"print_status":2}]})
        history = client.print_history()
        self.assertEqual(history["entries"][0]["_preview_url"],url)
        self.api.print_history.return_value = history
        self.agent._file_preview_worker = Mock()
        self.agent.load_print_history(self.page,1,42,"test")
        message = self.page.post_message.call_args.args[0]
        self.assertNotIn("_preview_url",message["history"]["entries"][0])
        fn, marker, token, urls = self.agent._file_preview_worker.submit.call_args.args
        with patch.object(p,"project_thumbnail",return_value="data:image/png;base64,abc"):
            fn(marker,token,urls)
        self.assertEqual(self.page.post_message.call_args.args[0]["file_preview_request"],42)

    def test_cloud_delete_requires_single_valid_id_and_confirmation(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"code": 1, "data": ""})
        client.delete_cloud_file(42)
        client.request.assert_called_once_with("POST", "/work/index/delFiles", {"idArr": [42]})
        for invalid in (False, 0, -1, "42", [42]):
            with self.assertRaises(p.CloudError):
                client.delete_cloud_file(invalid)
        client.request.return_value = {"code": 1, "data": None}
        with self.assertRaises(p.CloudError):
            client.delete_cloud_file(42)

    def test_cloud_delete_only_current_confirmed_listing(self):
        agent = self.agent
        self.api.cloud_files.side_effect = lambda _: {"page": 2, "entries": [
            {"name": "model.gcode", "_file_id": 42}], "has_more": False}
        agent.load_print_history(self.page, 2, 35, "test", collection="files")
        entry = self.page.post_message.call_args.args[0]["history"]["entries"][0]
        self.assertNotIn("_file_id", entry)
        self.assertTrue(entry["can_delete"])
        agent.delete_listed_file(self.page, 35, 0, "test", False)
        agent.delete_listed_file(self.page, 34, 0, "test", True)
        agent.delete_listed_file(self.page, 35, 0, "wrong", True)
        self.api.delete_cloud_file.assert_not_called()
        agent.delete_listed_file(self.page, 35, 0, "test", True)
        self.api.delete_cloud_file.assert_called_once_with(42)
        self.assertTrue(self.page.post_message.call_args.args[0]["file_delete_ok"])
        agent.delete_listed_file(self.page, 35, 0, "test", True)
        self.api.delete_cloud_file.assert_called_once()

    def test_cloud_file_id_does_not_accept_fractional_or_boolean_values(self):
        client = api.CloudApi()
        client.request = Mock(return_value={"data": [{"id": x} for x in
            (True, 1.0, "1.0", "42", 43, 2**53)]})
        self.assertEqual([x.get("_file_id") for x in client.cloud_files()["entries"]],
                         [None, None, None, 42, 43, None])

    def test_cloud_delete_stops_if_account_changes_during_recheck(self):
        agent = self.agent
        self.api.cloud_files.return_value = {"page": 2, "entries": [
            {"name": "model", "_file_id": 42}], "has_more": False}
        agent.load_print_history(self.page, 2, 35, "test", collection="files")
        def changed(_):
            self.state["token"] = "new"
            return {"entries": [{"name": "model", "_file_id": 42}]}
        self.api.cloud_files.side_effect = changed
        agent.delete_listed_file(self.page, 35, 0, "test", True)
        self.api.delete_cloud_file.assert_not_called()

    def test_cloud_delete_rechecks_file_identity(self):
        agent = self.agent
        self.api.cloud_files.side_effect = [
            {"page": 2, "entries": [{"name": "original", "_file_id": 42}], "has_more": False},
            {"page": 2, "entries": [{"name": "different", "_file_id": 42}], "has_more": False}]
        agent.load_print_history(self.page, 2, 35, "test", collection="files")
        agent.delete_listed_file(self.page, 35, 0, "test", True)
        self.api.delete_cloud_file.assert_not_called()
        self.assertFalse(self.page.post_message.call_args.args[0]["file_delete_ok"])

    def test_cloud_files_survive_optional_quota_failure(self):
        self.api.cloud_files.return_value = {"page": 1, "entries": [], "has_more": False}
        self.api.cloud_storage.side_effect = p.CloudError("unavailable")
        self.agent.load_print_history(self.page, 1, 23, "test", collection="files")
        messages = [call.args[0] for call in self.page.post_message.call_args_list]
        self.assertEqual(messages[0]["history_request"], 23)
        self.assertEqual(messages[1], {"cloud_storage": None, "storage_request": 23})

    def test_cloud_files_use_account_scoped_collection(self):
        self.api.cloud_files.return_value = {"page": 1, "entries": [], "has_more": False}
        self.api.cloud_storage.return_value = {"used": 50, "total": 100}
        self.agent.load_print_history(self.page, 1, 21, "test", collection="files")
        self.api.cloud_files.assert_called_once_with(1)
        self.api.print_history.assert_not_called()
        self.assertEqual(self.page.post_message.call_args_list[0].args[0]["history_request"], 21)
        self.assertEqual(self.page.post_message.call_args.args[0]["cloud_storage"], {"used": 50, "total": 100})
        self.agent.load_print_history(self.page, 1, 22, "wrong", collection="files")
        self.api.cloud_files.assert_called_once()

    def test_history_pagination_and_safe_projection(self):
        client = api.CloudApi()
        job = {"id": 5, "printer_id": 1, "gcode_name": "model.gcode", "print_status": 2,
               "create_time": 1760000000, "private_url": "https://example.invalid/secret"}
        client.request = Mock(return_value={"data": [job] * 19 + [None]})
        history = client.print_history(2)
        client.request.assert_called_once_with("GET", "/work/project/getProjects", query={"page": 2, "limit": 20})
        self.assertTrue(history["has_more"])
        self.assertEqual(len(history["entries"]), 19)
        self.assertEqual(history["entries"][0], {"name": "model.gcode", "printer_id": "1",
                         "created": "1760000000", "state": "Completed"})
        client.request.return_value = {"data": [dict(job, print_status=3), dict(job, print_status=1, pause=1),
                                               dict(job, print_status="invalid")]}
        history = client.print_history(3)
        self.assertFalse(history["has_more"])
        self.assertEqual([x["state"] for x in history["entries"]], ["Stopped", "Paused", "Unknown"])
        with self.assertRaises(p.CloudError):
            client.print_history(0)

    def test_history_does_not_leak_across_accounts(self):
        agent = self.agent
        self.api.print_history.side_effect = lambda _: self.state.update(token="new") or {"entries": []}
        agent.load_print_history(self.page, 1, 1, "test")
        self.page.post_message.assert_not_called()
        agent.load_print_history(self.page, 1, 2, "test")
        self.api.print_history.assert_called_once_with(1)

    def test_history_resolves_printer_and_cleans_generated_name(self):
        self.agent.printers = [{"id": 1, "name": "Kobra S1"}]
        self.api.print_history.return_value = {"page": 1, "has_more": False, "entries": [
            {"name": "model-job-abcd1234.gcode", "printer_id": "1", "created": "", "state": "Completed"}]}
        self.agent.load_print_history(self.page, 1, 42, "test")
        message = self.page.post_message.call_args.args[0]
        self.assertEqual(message["history_request"], 42)
        self.assertEqual(message["history"]["entries"][0]["printer"], "Kobra S1")
        self.assertEqual(message["history"]["entries"][0]["name"], "model")

    def test_api_code_zero_is_a_cloud_error(self):
        response = io.BytesIO(json.dumps({"code": 0, "msg": "No slicer found"}).encode())
        with patch.object(api.urllib.request, "urlopen", return_value=response):
            with self.assertRaisesRegex(api.CloudError, "No slicer found"):
                api.CloudApi().profile()

    def test_cloud_error_codes(self):
        for code, error in [(10001, api.AuthError), (500, api.CloudError)]:
            response = io.BytesIO(json.dumps({"code": code}).encode())
            with patch.object(api.urllib.request, "urlopen", return_value=response):
                with self.assertRaises(error) as result:
                    api.CloudApi().profile()
                self.assertIs(type(result.exception), error)

    def test_mqtt_packet(self):
        payload = b"x" * 200
        sock = Mock()
        sock.recv = io.BytesIO(b"0" + mqtt._remaining(len(payload)) + payload).read
        self.assertEqual(mqtt._packet(sock), (3, payload))
        sock.recv = io.BytesIO(b"0" + b"\xff" * 4).read
        with self.assertRaises(ConnectionError):
            mqtt._packet(sock)

    def test_mqtt_publish_payload_validates_topic_and_json(self):
        topic = b"anycubic/test"
        body = struct.pack("!H", len(topic)) + topic
        self.assertEqual(mqtt._publish_payload(0x30, body + b'{"progress":25}'), {"progress":25})
        self.assertEqual(mqtt._publish_payload(0x31, body + b'{}'), {})
        for invalid in (b"[]", b"null", b"42", b"not-json", b"\xff"):
            self.assertIsNone(mqtt._publish_payload(0x30, body + invalid))
        for malformed in (b"", b"\x00\x00{}", b"\x00\x10short", b"\x00\x01\xff{}", b"\x00\x01#{}"):
            with self.assertRaises(ConnectionError):
                mqtt._publish_payload(0x30, malformed)
        with self.assertRaises(ConnectionError):
            mqtt._publish_payload(0x32, body + b"{}")

    def test_mqtt_invalid_credentials_report_auth_without_connection(self):
        client = mqtt.MqttTelemetry("x" * 246, "fake", "model", "key", Mock())
        with patch.object(mqtt.socket, "create_connection") as connect:
            client._run()
            connect.assert_not_called()
        self.assertEqual(client.state, "auth")
        client.on_state.assert_not_called()

    def test_queued_command_is_bound_to_displayed_device(self):
        page = p.CloudPage()
        page.post_message = Mock()
        self.agent._ui_worker = Mock()
        page.on_message({"action": "pause", "device_id": 1})
        fn, *args = self.agent._ui_worker.submit.call_args.args
        self.agent.select(2)
        fn(*args)
        self.api.control.assert_not_called()
        self.assertTrue(page.post_message.call_args.args[0]["error"])

    def test_cloud_print_does_not_switch_monitor(self):
        params = Params(filename="job.gcode", dev_id="2", ams_mapping="[]")
        result = self.agent.start_print(params, None, None, None)
        self.assertEqual(result, 0)
        self.assertEqual(self.agent.selected, 1)
        self.assertEqual(self.api.upload_and_print.call_args.args[0], 2)
        self.api.status.assert_not_called()

    def test_bad_archive(self):
        self.path.write_bytes(b"not an archive")
        result = self.agent.start_print(Params(filename=self.path), None, None, None)
        self.assertNotEqual(result, 0)
        self.api.upload_and_print.assert_not_called()

    def test_expired_cache_not_returned(self):
        self.agent._status_cache[1] = (time.monotonic() - 60, {"progress": 10})
        self.api.status.side_effect = p.CloudError("timeout")
        self.assertIsNone(self.agent._fetch_printer_status(1)[1])

    def test_mqtt_and_api_primitives(self):
        ctx = mqtt._broker_context()
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertIn(mqtt._BROKER_KEY, ssl.PEM_cert_to_DER_cert(mqtt._BROKER_CA))
        self.assertEqual(len(mqtt._rsa_encrypt(b"test")), 256)
        headers = api.CloudApi("example")._headers()
        self.assertIn("example", headers.values())
        self.assertTrue(api._ssl_context().check_hostname)

    def test_package_registration(self):
        self.assertEqual(Path(p.__file__).resolve().parents[1], package_root.resolve())
        self.assertIn("orca.onMessage", p.CloudPage().get_ui())
        registered = []
        requests = []

        def permissions(*, fs_readwrite, network_http, network_socket, process, threading):
            self.assertTrue(threading)
            self.assertIn("mqtt-universe.anycubic.com", network_socket)
            self.assertIn("https://cloud-universe.anycubic.com", network_http)
            self.assertIn(str(p.DATA_DIR / "*"), fs_readwrite)
            requests.append(process)

        with patch.multiple(p.orca, create=True, request_permissions=permissions,
                            register_capability=registered.append), patch.object(p.sys, "platform", "linux"), \
                patch.object(p.shutil, "which", lambda name: "/bin/chromium" if name == "chromium" else None):
            p.AnySharikPlugin().register_capabilities()
            self.assertEqual(requests, [[p.shlex.join(p._login_browser_command("/bin/chromium", p.LOGIN_PROFILE_DIR)),
                                         "/bin/chromium https://cloud-universe.anycubic.com/"]])
        self.assertEqual(registered, [p.CloudAgent, p.CloudPage])

    def test_temperature_history_is_standalone_and_always_visible(self):
        ui = p.CloudPage().get_ui()
        self.assertIn(
            '\n    </div>\n    <div class="analytics-row">\n    <section class="card temperature-history" id="temperature-history">',
            ui,
        )
        self.assertIn('<canvas id="plot"></canvas>', ui)
        self.assertNotIn('class="camera-history"', ui)
        self.assertNotIn('q("history")', ui)

    def test_dashboard_preserves_readable_scale_and_resizes_plot(self):
        ui = p.CloudPage().get_ui()
        self.assertIn("html, body {", ui)
        self.assertIn("overflow: auto;", ui)
        self.assertIn('plotObserver.observe(q("plot"));', ui)
        self.assertNotIn("dashboard.style.transform", ui)
        self.assertIn("grid-template-columns:minmax(0,1fr)", ui)

    def test_host_defaults_do_not_override_plugin_controls(self):
        ui = p.CloudPage().get_ui()
        self.assertIn('body button {', ui)
        self.assertIn('html body {', ui)
        self.assertIn('body button:hover:not(:disabled)', ui)
        self.assertIn('data-anysharik-theme="dark"', ui)
        self.assertIn(':root[data-anysharik-theme="light"]', ui)
        self.assertNotIn('var(--orca-', ui)
        self.assertIn('id="appearance-theme"', ui)
        self.assertIn('class="modal wide material-dialog"', ui)
        self.assertIn('id="account-profile-email"', ui)
        self.assertIn('class="permission-note"', ui)

    def test_equipment_visuals_use_safe_colors_and_camera_states(self):
        ui = p.CloudPage().get_ui()
        self.assertIn("function safeSpoolColor(value)", ui)
        self.assertIn('class="camera-connecting-hint" role="status"', ui)
        self.assertIn('class="slot-color" aria-hidden="true"', ui)
        self.assertIn("camera-stage.connecting:has(video[hidden])", ui)
        self.assertIn("drying-active", ui)

    def test_camera_chrome_uses_active_theme_tokens(self):
        ui = p.CloudPage().get_ui()
        css = ui.split("<style>", 1)[1].split("</style>", 1)[0]
        self.assertIn('class="camera-idle-icon" aria-hidden="true"', ui)
        self.assertIn('stroke="currentColor"', ui.split('class="camera-idle-icon"', 1)[1].split("</span>", 1)[0])
        self.assertIn("border-top-color:var(--accent)", css)
        self.assertIn("background:var(--accent-soft); border-color:color-mix(in srgb,var(--accent) 50%,var(--panel-edge)); color:var(--accent-text)", css)
        self.assertIn("object-fit:contain;background:var(--surface-2)", css)
        self.assertIn(".camera-stage:fullscreen::backdrop { background:var(--canvas); }", css)
        self.assertNotRegex(css, r'(?m)^[^\n{]*camera[^\n{]*\{[^\n}]*#[0-9a-fA-F]{3,8}\b')
        for theme in ("dark", "light", "graphite", "nebula", "amber", "forest", "arctic"):
            self.assertNotIn(f':root[data-anysharik-theme="{theme}"] #card-camera', css)
            self.assertNotIn(f':root[data-anysharik-theme="{theme}"] .camera-start-panel', css)

    def test_axis_grid_and_current_material_swatch(self):
        ui = p.CloudPage().get_ui()
        self.assertIn("grid-area:1/2", ui)
        self.assertIn("grid-area:3/2", ui)
        self.assertIn("min-height:44px", ui)
        self.assertIn("function materialPalette(color)", ui)
        self.assertIn("function renderMaterialSwatches()", ui)
        self.assertIn('button.setAttribute("aria-pressed"', ui)

    def test_dashboard_instruments_preserve_existing_controls(self):
        ui = p.CloudPage().get_ui()
        for element in ("job-layers", "job-remaining", "job-eta", "bar-fan-model",
                        "bar-fan-aux", "bar-fan-exhaust"):
            self.assertIn('id="' + element + '"', ui)
        self.assertIn('class="job-stats" hidden', ui)
        self.assertIn('class="axis-group axis-xy"', ui)
        self.assertIn('class="axis-group axis-z"', ui)
        self.assertIn("requestAxis('Z',-1)", ui)
        self.assertIn("requestAxis('Z',+1)", ui)
        self.assertIn("requestAxis('XY',0)", ui)
        self.assertIn('remaining && !isPaused', ui)
        self.assertIn('!isActiveJob', ui)
        self.assertIn('motion-unavailable', ui)

    def test_shared_design_tokens_and_accessible_states(self):
        ui = p.CloudPage().get_ui()
        for token in ("--surface-elevated", "--border-strong", "--radius-lg",
                      "--shadow-modal", "--motion-fast", "--accent-text"):
            self.assertIn(token + ":", ui)
            self.assertIn("var(" + token + ")", ui)
        self.assertIn("prefers-reduced-motion: reduce", ui)
        self.assertIn("select:focus-visible", ui)
        self.assertIn('id="cloud-upload-button" class="primary"', ui)
        self.assertIn('q("history-modal").dataset.mode', ui)
        self.assertIn("appendFileActions(appendFilePreview", ui)
        for token in ("--bg", "--canvas", "--fg", "--accent", "--font"):
            self.assertIn(token + ":", ui)
            self.assertIn("var(" + token + ")", ui)
        for host_token in ("--orca-bg", "--orca-fg", "--orca-accent", "--orca-font"):
            self.assertNotIn(host_token, ui)
        self.assertIn('data-anysharik-theme="dark"', ui)
        self.assertIn(':root[data-anysharik-theme="light"]', ui)

    def test_axis_uses_printer_order_without_project(self):
        client = api.CloudApi()
        client.status = Mock(return_value=self.idle_status())
        client.request = Mock(return_value={"data": {"id": 3}})
        for axis, step, axis_id, mode in [
            ("XY", 0, 4, 2), ("Z", 0, 3, 2), ("Z", 1, 3, 1), ("Z", -1, 3, 0),
            ("X", -1, 1, 0), ("Y", 5, 2, 1), ("Y", 50, 2, 1), ("Z", -15, 3, 0),
        ]:
            client.move_axis(1, axis, step, lambda: True)
            client.request.assert_called_with("POST", "/work/operation/sendOrder", {
                "printer_id": 1, "order_id": "201",
                "data": {"axis": axis_id, "move_type": mode, "distance": abs(step)},
            })

    def test_project_id_comes_from_active_task_not_printer_id(self):
        client = api.CloudApi()
        client.status = Mock(return_value={"id": 1, "project": {"task_id": 12345}})
        self.assertEqual(client.project_id(1), 12345)
        client.status.return_value = {"id": 1, "project": None}
        self.assertEqual(client.project_id(1), 0)

    def test_cancel_targets_active_task_and_waits_for_cancellation(self):
        client = api.CloudApi()
        client.status = Mock(return_value={
            "id": 1, "device_status": 1, "is_printing": 2,
            "project": {"task_id": 12345, "print_status": 1},
        })
        client.request = Mock(side_effect=[
            {"code": 1},
            {"code": 1, "data": [{"id": 12345, "printer_id": 1,
                                   "print_status": 3, "reason": 10601}]},
        ])
        result = client.control(1, "stop")
        self.assertEqual(result["print_status"], 3)
        order = client.request.call_args_list[0].args[2]
        self.assertEqual(order["order_id"], 4)
        self.assertEqual(order["printer_id"], 1)
        self.assertEqual(order["project_id"], 12345)
        self.assertIsNone(order["data"])

    def test_cancel_idle_printer_sends_no_order(self):
        client = api.CloudApi()
        client.status = Mock(return_value={"id": 1, "device_status": 1, "is_printing": 1})
        client.request = Mock()
        with self.assertRaisesRegex(api.CloudError, "active print"):
            client.control(1, "stop")
        client.request.assert_not_called()

    def test_cancel_does_not_target_a_different_or_completed_job(self):
        for status in (
            {"id": 2, "device_status": 1, "is_printing": 2,
             "project": {"task_id": 12345, "print_status": 1}},
            {"id": 1, "device_status": 1, "is_printing": 1,
             "project": {"task_id": 12345, "print_status": 2}},
        ):
            with self.subTest(status=status):
                client = api.CloudApi()
                client.status = Mock(return_value=status)
                client.request = Mock()
                with self.assertRaises(api.CloudError):
                    client.cancel_print(1)
                client.request.assert_not_called()

    def test_cancel_waits_for_task_status_when_printer_goes_idle(self):
        client = api.CloudApi()
        client.status = Mock(side_effect=[
            {"id": 1, "device_status": 1, "is_printing": 2,
             "project": {"task_id": 12345, "print_status": 1}},
            {"id": 1, "device_status": 1, "is_printing": 1, "project": None},
        ])
        client.request = Mock(side_effect=[
            {"code": 1},
            {"code": 1, "data": [{"id": 12345, "printer_id": 1, "print_status": 1}]},
            {"code": 1, "data": [{"id": 12345, "printer_id": 1, "print_status": 3}]},
        ])
        with patch.object(api.time, "sleep"):
            result = client.cancel_print(1)
        self.assertEqual(result["print_status"], 3)
        self.assertEqual(client.status.call_count, 2)
        self.assertEqual(client.request.call_count, 3)

    @staticmethod
    def idle_status():
        return {"id": 1, "model": "Anycubic Kobra S1", "device_status": 1, "is_printing": 1,
                "tools": [{"function_name": "Moving XYZ-axis", "status": 1}]}

    def test_axis_rejects_invalid_or_unsafe_commands(self):
        client = api.CloudApi()
        client.request = Mock()
        client.status = Mock(return_value=self.idle_status())
        for axis, step in [("XY", 1), ("Y", 51), ("Z", -49), ("Z", True), ("X", None), ("A", 1)]:
            with self.assertRaises(api.CloudError):
                client.move_axis(1, axis, step, lambda: True)
        client.status.assert_not_called()
        with self.assertRaises(api.CloudError):
            client.move_axis(1, "X", 1, lambda: False)
        for change in ({"id": 2}, {"tools": []}, {"model": "unknown"}, {"device_status": 2},
                       {"is_printing": 2}, {"is_printing": None}, {"project": {"id": 1}}):
            client.status.return_value = dict(self.idle_status(), **change)
            with self.assertRaises(api.CloudError):
                client.move_axis(1, "X", 1, lambda: True)
        client.request.assert_not_called()

    def test_axis_requires_confirmation(self):
        self.agent.printers = [{"id": 1}]
        page = p.CloudPage()
        with self.assertRaises(api.CloudError):
            page._handle(self.agent, {"axis": "X", "distance": 1}, "axis", 1)
        self.api.move_axis.assert_not_called()

    def test_transport_reports_fallback_and_device_state(self):
        self.agent.mqtt = Params(state="tls")
        state = self.agent._transport(dict(self.idle_status(), multi_color_box={}))
        self.assertFalse(state["mqtt"])
        self.assertTrue(state["motion"])
        self.assertTrue(state["online"])
        self.assertFalse(state["has_ace"])
        self.assertEqual(state["mqtt_state"], "tls")
        self.agent._last_mqtt = time.monotonic()
        self.assertTrue(self.agent._transport(self.idle_status())["mqtt"])

    def test_mqtt_partial_reports_keep_job_and_ignore_ack(self):
        agent = self.agent
        agent.selected, agent.mqtt, agent._page = 1, Mock(), self.page
        agent._status_cache[1] = (0, {"device_status": 1, "parameter": {"curr_hotbed_temp": 56},
                                     "project": {"task_id": 12, "progress": 25, "print_status": 1}})
        for ack in ({"msgid": "1"}, {"state": "done", "data": None}, {"data": {"camera": True}}):
            agent._mqtt_state(agent.mqtt, 1, ack)
        self.assertIsNone(agent._last_mqtt)
        self.page.post_message.assert_not_called()
        for report in ({"curr_nozzle_temp": 210}, {"fan_speed_pct": 80}, {"progress": 26}):
            agent._mqtt_state(agent.mqtt, 1, {"state": "done", "data": report})
        message = self.page.post_message.call_args.args[0]
        self.assertTrue(message["mqtt"])
        status = message["status"]
        self.assertEqual((status["nozzle"], status["bed"], status["fan_model"]), (210, 56, 80))
        self.assertEqual((status["state"], status["progress"]), ("Printing", 26))

    def test_mqtt_tls_diagnostics(self):
        for cert, error, reason, expected in [
            (False, ssl.SSLError(), "TLSV13_ALERT_CERTIFICATE_REQUIRED", "no_cert"),
            (False, ssl.SSLError(), "SSLV3_ALERT_HANDSHAKE_FAILURE", "handshake_no_cert"),
            (True, ssl.SSLError(), "SSLV3_ALERT_HANDSHAKE_FAILURE", "handshake"),
            (True, ssl.SSLError(), "OTHER", "tls"),
            (False, ssl.SSLCertVerificationError(), None, "verify"),
            (True, OSError(), None, "cert_load"),
        ]:
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                if cert:
                    (root / "mqtt-client.pem").touch()
                client = mqtt.MqttTelemetry("test", "fake", "model", "key", Mock())
                ctx = Mock()
                if isinstance(error, ssl.SSLError):
                    error.reason = reason
                    ctx.wrap_socket.side_effect = error
                else:
                    ctx.load_cert_chain.side_effect = error
                with patch.object(mqtt, "DATA_DIR", root), patch.object(mqtt.socket, "create_connection"), \
                        patch.object(mqtt, "_broker_context", return_value=ctx), \
                        patch.object(client.stop_event, "wait", side_effect=lambda _: client.stop_event.set()):
                    client._run()
                self.assertEqual(client.state, expected)
                client.on_state.assert_not_called()

    def test_mqtt_separate_key_and_broker_auth_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            cert = Path(folder) / "mqtt-client.pem"
            key = Path(folder) / "mqtt-client.key"
            cert.touch()
            key.touch()
            client = mqtt.MqttTelemetry("test", "fake", "model", "key", Mock())
            ctx = Mock()
            ctx.wrap_socket.return_value.recv = io.BytesIO(b"\x20\x02\x00\x05").read
            with patch.object(mqtt, "DATA_DIR", Path(folder)), patch.object(mqtt.socket, "create_connection"), \
                    patch.object(mqtt, "_broker_context", return_value=ctx):
                client._run()
            ctx.load_cert_chain.assert_called_once_with(str(cert), keyfile=str(key), password=b"")
            self.assertEqual(client.state, "auth")
            client.on_state.assert_not_called()
