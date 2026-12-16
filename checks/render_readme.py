"""Capture the real plugin WebView with offline, fictional demonstration data."""
from datetime import datetime, timezone
from pathlib import Path
import runpy
import tempfile

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "anysharik_cloud"
PAGE = runpy.run_path(str(PACKAGE / "anysharik_cloud" / "page_ui.py"))["PAGE"]

DEMO = {
    "auth": True, "email": "demo@example.invalid", "selected": 1,
    "printers": [
        {"id": 1, "name": "Workshop Kobra S1", "model": "Anycubic Kobra S1",
         "online": True, "has_ace": True, "cn": "DEMO-S1", "firmware": "Demo",
         "ace_name": "ACE Pro", "ace_firmware": "Demo"},
        {"id": 2, "name": "Home Kobra S1", "model": "Anycubic Kobra S1",
         "online": True, "has_ace": True},
    ],
    "status": {
        "state": "Printing", "progress": 64, "file": "Phone holder",
        "curr_layer": 96, "total_layers": 150, "remain_min": 42,
        "nozzle": 235, "nozzle_target": 235, "bed": 75, "bed_target": 75,
        "chamber_target": 35, "fan_model": 80, "fan_aux": 35, "fan_exhaust": 40,
        "light_on": True, "speed_mode": 1,
        "slots": [
            {"type": "PETG", "color": "#2b9c91"},
            {"type": "PETG", "color": "#e8e8e8"},
            {"type": "ABS", "color": "#404653"},
            {"type": "Empty", "color": ""},
        ],
        "drying": {"on": False, "cur": 28, "target": 55, "hours": 8, "preset": "PETG"},
    },
    "mqtt": True, "mqtt_state": "subscribed", "motion": False,
}


def main():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        source = Path(tmp) / "preview.html"
        source.write_text(PAGE, encoding="utf-8")
        browser = pw.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1666, "height": 835}, device_scale_factor=1,
            color_scheme="dark", locale="en-US", timezone_id="UTC",
        )
        # No real cloud, printer, credentials or bridge calls are used.
        context.route("https://**/*", lambda route: route.abort())
        context.route("http://**/*", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.add_init_script("""
            window.orca = {
                onMessage: callback => { window.demoReceive = callback; },
                postMessage: message => { (window.demoMessages ||= []).push(message); }
            };
        """)
        page.clock.set_fixed_time(datetime(2026, 12, 16, 8, 36, tzinfo=timezone.utc))
        page.goto(source.as_uri(), wait_until="load")
        page.evaluate("data => window.demoReceive(data)", DEMO)
        page.evaluate("""() => {
            samples.length = 0;
            for (let i = 0; i <= 60; i++) {
                samples.push({at: Date.now() - (60-i)*10000,
                    nozzle: 235 + Math.sin(i*1.1)*1.6,
                    bed: 75 + Math.sin(i*.5)*.8});
            }
            plotTemperatures();
        }""")
        page.locator("#auth-gate").wait_for(state="hidden")
        # Host theme changes must not affect the plugin's own palette.
        theme_values = """() => {
            const style=getComputedStyle(document.documentElement);
            return ['--bg','--fg','--accent','--surface','--font'].map(k=>style.getPropertyValue(k).trim());
        }"""
        initial_theme = page.evaluate(theme_values)
        page.evaluate("""() => {
            const root=document.documentElement;
            root.dataset.orcaTheme='light';
            root.style.setProperty('--orca-bg','#ffffff');
            root.style.setProperty('--orca-fg','#111111');
            root.style.setProperty('--orca-accent','#ff00ff');
            root.style.setProperty('--orca-font','monospace');
        }""")
        assert page.evaluate(theme_values) == initial_theme
        assert page.locator("#account-modal #appearance-theme").count() == 0
        page.locator("#panel-settings-button").click()
        assert page.locator("#panel-settings-modal").is_visible()
        assert page.locator("#account-modal").is_hidden()
        page.locator("#appearance-theme").select_option("light")
        assert page.evaluate("() => document.documentElement.dataset.anysharikTheme") == "light"
        assert page.evaluate(theme_values) != initial_theme
        assert page.evaluate("() => localStorage.getItem('anysharik.theme')") == "light"
        palettes = {tuple(initial_theme)}
        for theme in ("light", "graphite", "nebula", "amber", "forest", "arctic"):
            page.locator("#appearance-theme").select_option(theme)
            palette = tuple(page.evaluate(theme_values))
            assert palette not in palettes
            palettes.add(palette)
            assert page.evaluate("() => localStorage.getItem('anysharik.theme')") == theme
        assert page.evaluate("""() => {
            window.demoMessages=[];
            setPanelPreference('density','compact');
            setPanelPreference('motion','reduced');
            setPanelPreference('cameraFit','cover');
            setPanelPreference('cameraInfo','hide');
            setPanelPreference('chart','30');
            plotTemperatures();
            if(q('chart-period').textContent!=='30 min' || TEMPERATURE_SAMPLE_LIMIT!==1801) return false;
            if(getComputedStyle(q('camera-video')).objectFit!=='cover') return false;
            if(getComputedStyle(q('camera-format')).display!=='none') return false;
            if(getComputedStyle(q('panel-settings-modal').querySelector('.modal')).animationName!=='none') return false;
            if(document.documentElement.dataset.anysharikDensity!=='compact') return false;
            if(localStorage.getItem('anysharik.chart')!=='30') return false;
            setPanelPreference('chart','5');
            if(TEMPERATURE_SAMPLE_LIMIT!==301 || samples.some(s=>s.at<Date.now()-300000)) return false;
            setPanelPreference('chart','999');
            if(TEMPERATURE_SAMPLE_LIMIT!==301) return false;
            resetPanelSettings();
            return TEMPERATURE_SAMPLE_LIMIT===601 && demoMessages.length===0 &&
                document.documentElement.dataset.anysharikTheme==='dark' &&
                document.documentElement.dataset.anysharikDensity==='normal';
        }"""), "Display preferences apply, validate, persist and reset without printer commands"
        assert page.evaluate(theme_values) == initial_theme
        page.locator("#settings-language").select_option("ru")
        assert page.locator("#panel-settings-title").inner_text() == "Настройки панели"
        page.locator("#settings-language").select_option("en")
        assert page.locator("#panel-settings-title").inner_text() == "Panel settings"
        page.keyboard.press("Escape")
        assert page.locator("#panel-settings-modal").is_hidden()
        assert page.locator(".sidebar .plugin-version").inner_text().startswith("v")
        assert page.locator(".sidebar .plugin-update").is_hidden()
        assert page.evaluate("() => demoMessages.some(m => m.action === 'check_plugin_update')") or page.evaluate("() => { requestPluginUpdate(); return demoMessages.some(m => m.action === 'check_plugin_update'); }")
        page.evaluate("() => demoReceive({plugin_latest_version:'99.0.0'})")
        assert page.locator(".sidebar .plugin-update").is_visible()
        assert page.locator(".sidebar .plugin-update-version").inner_text() == "v99.0.0"
        page.locator(".sidebar .plugin-update summary").click()
        assert page.locator(".sidebar .plugin-update p").is_visible()
        page.evaluate("() => switchLanguage()")
        assert "Доступно обновление" in page.locator(".sidebar .plugin-update summary").inner_text()
        page.evaluate("() => switchLanguage()")
        page.evaluate("() => demoReceive({plugin_latest_version:'0.0.1'})")
        assert page.locator(".sidebar .plugin-update").is_hidden()
        page.locator("#panel-settings-button").focus()
        assert page.locator("#panel-settings-button").evaluate("(el) => el === document.activeElement")
        assert page.locator("#progress-text").inner_text() == "64%"
        assert page.locator("#job-file").inner_text() == "Phone holder"
        page.evaluate("document.fonts.ready")
        if errors:
            raise RuntimeError("; ".join(errors))
        page.screenshot(path=str(PACKAGE / "panel.png"), animations="disabled")
        # Exercise the actual browser DOM, not merely HTML string presence.
        page.evaluate("""() => {
            window.demoPrinterButton = document.querySelector("#printer-list button");
            window.demoSlotButton = document.querySelector("#ace-tray button");
            demoSlotButton.focus();
        }""")
        page.evaluate("data => window.demoReceive(data)", {
            "device_id": 1, "mqtt": True, "status": dict(DEMO["status"], progress=65)
        })
        assert page.evaluate("""() =>
            demoPrinterButton === document.querySelector("#printer-list button") &&
            demoSlotButton === document.querySelector("#ace-tray button") &&
            document.activeElement === demoSlotButton
        """), "Unchanged printer and slot controls must retain identity and focus"
        assert page.locator("#progress-text").inner_text() == "65%"
        assert page.locator("#btn-resume").is_disabled()
        page.evaluate("() => window.demoReceive({message:'Demo status message'})")
        assert page.locator("#btn-resume").is_disabled()
        updated_slots = [dict(DEMO["status"]["slots"][0], type="PLA"), *DEMO["status"]["slots"][1:]]
        page.evaluate("data => window.demoReceive(data)", {
            "device_id": 1, "mqtt": True, "status": dict(DEMO["status"], slots=updated_slots)
        })
        assert page.locator("#ace-tray .spool-type").first.inner_text() == "PLA"
        page.evaluate("() => window.demoReceive({device_id:1, online:false})")
        assert page.locator("#ace-tray button").first.is_disabled()
        assert page.locator("#btn-pause").is_disabled()
        assert page.locator("#btn-cancel").is_disabled()
        assert page.evaluate("""() => {
            samples.length = 0;
            const now = Date.now();
            for (let i=0; i<=2400; i++) recordTemperature(now-600000+i*250, 210+i%4, 60);
            return samples.length === 601 &&
                samples[0].at === now-599250 &&
                samples[600].at === now &&
                samples[0].nozzle === 213;
        }"""), "Continuous telemetry must retain bounded ten-minute history"
        assert page.evaluate("""() => {
            const now = Date.now();
            recordTemperature(now+100, 222, 61);
            if (samples.length !== 601 || samples[600].nozzle !== 222) return false;
            recordTemperature(now+601000, 225, 62);
            if (samples.length !== 1) return false;
            recordTemperature(now, 230, null);
            if (samples.length !== 1 || samples[0].at !== now) return false;
            recordTemperature(now+1000, NaN, Infinity);
            return samples.length === 1;
        }"""), "Bucket replacement, expiration, clock rollback and invalid values"
        assert page.evaluate("""() => {
            plotTemperatures();
            const canvas = document.getElementById("plot");
            const width = canvas.width, height = canvas.height;
            plotTemperatures();
            return canvas.width === width && canvas.height === height;
        }""")
        assert page.evaluate("""() => {
            window.demoReceive({auth:true, selected:1,
                printers:[{id:1,name:"Demo",online:true}], refresh_retry:false});
            app.lastAt = Date.now()-25000;
            app.live = false;
            window.demoReceive({device_id:1, poll_retry_after_s:10, error:true});
            return q("connection").textContent === "Cloud status unavailable" &&
                q("connection-note").textContent.includes("Retry in 10 s") &&
                q("connection-note").textContent.includes("25 s ago");
        }"""), "A failed poll shows retry delay and stale data age"
        page.evaluate("data => window.demoReceive(data)", {
            "device_id": 1, "mqtt": True, "status": DEMO["status"]
        })
        assert page.locator("#connection").inner_text() == "MQTT live"
        assert "Retry in 10 s" in page.locator("#connection-note").inner_text()
        page.evaluate("data => window.demoReceive(data)", {
            "device_id": 1, "mqtt": False, "poll_retry_after_s": 0, "status": DEMO["status"]
        })
        assert page.locator("#connection").inner_text() == "Cloud · HTTPS"
        assert "Retry" not in page.locator("#connection-note").inner_text()
        assert page.evaluate("""() => {
            window.demoReceive({auth:true, selected:0, printers:[], refresh_retry:true, retry_after_s:20});
            if (q("connection").textContent !== "Cloud reconnecting" ||
                !q("connection-note").textContent.includes("Retry in 20 s")) return false;
            window.demoMessages = [];
            requestBackgroundStatus();
            return demoMessages.length === 1 &&
                demoMessages[0].action === "refresh" && demoMessages[0].automatic === true;
        }"""), "An authenticated page with no selected printer must retry cloud discovery"
        assert page.evaluate("""() => {
            window.demoReceive({auth:false, refresh_retry:false});
            window.demoMessages = [];
            requestBackgroundStatus();
            return demoMessages.length === 0;
        }"""), "Logout must stop automatic recovery"
        page.evaluate("data => window.demoReceive(data)", DEMO)
        assert page.evaluate("""() => {
            window.demoMessages=[];
            toggleCamera();
            const first=cameraSid;
            if(!first || demoMessages[0].session_id!==first) return false;
            toggleCamera();
            if(cameraSid!==null || demoMessages[1].action!=="camera_close" ||
                demoMessages[1].session_id!==first) return false;
            toggleCamera();
            const second=cameraSid;
            window.demoReceive({device_id:1,camera_session_id:first,camera_credentials:{token:"old"}});
            window.demoReceive({device_id:1,camera_session_id:first,camera_error:true,error:true});
            if(!second || first===second || cameraSid!==second || cameraPc!==null) return false;
            window.demoReceive({device_id:1,camera_session_id:second,camera_error:true,error:true});
            return cameraSid===null && q("camera-state").textContent==="Camera connection failed";
        }"""), "Camera opening is cancellable and late credentials/errors cannot affect a new session"
        page.evaluate("data => window.demoReceive(data)", DEMO)
        assert page.evaluate("""() => {
            app.targets = {nozzle:235, bed:75, fan_model:80};
            window.demoMessages=[];
            openControlModal();
            if(q("cm-fan-aux").value!=="" || !q("cm-chamber").disabled) return false;
            saveControlModal();
            if(demoMessages.length!==0) return false;
            openControlModal();
            q("cm-fan-model").value="0";
            saveControlModal();
            return demoMessages.length===1 &&
                JSON.stringify(demoMessages[0].settings)==='{"fan_speed_pct":0}';
        }"""), "Only explicitly changed fields may be sent, including intentional zero"
        page.evaluate("data => window.demoReceive(data)", DEMO)
        assert page.evaluate("""() => {
            window.demoReceive({device_id:1,mqtt:true,status:{...app.lastStatus,
                fan_model:0,fan_aux:45,fan_age_s:{fan_model:70,fan_aux:0,fan_exhaust:0}}});
            if(q("fan-model").textContent!=="0%" || q("fan-model").dataset.stale!=="true") return false;
            app.fanAt.fan_model=Date.now()-120000;
            updateFanDisplay();
            if(q("fan-model").textContent!=="—" || q("fan-aux").textContent!=="45%") return false;
            const status={...app.lastStatus};
            delete status.fan_aux;
            window.demoReceive({device_id:1,mqtt:false,status});
            return q("fan-aux").textContent==="—" && app.targets.fan_aux===undefined;
        }"""), "Expired and missing fan readings must not remain in UI or settings"
        assert page.evaluate("""() => {
            window.demoMessages=[];
            openAccountModal();
            requestDiagnostics();
            const req=demoMessages[0].request_id;
            window.demoReceive({diagnostics_request:req-1,diagnostics_report:"stale"});
            if(!q("diagnostics-copy").disabled) return false;
            window.demoReceive({diagnostics_request:req,diagnostics_report:"AnySharik report"});
            if(q("diagnostics-report").value!=="AnySharik report" || q("diagnostics-copy").disabled) return false;
            closeAccountModal();
            window.demoReceive({diagnostics_request:req,diagnostics_report:"late"});
            return q("diagnostics-report").value==="" && q("diagnostics-copy").disabled;
        }"""), "Diagnostics report is local to the current account dialog request"
        # Full HD monitors have a smaller usable WebView after Orca's chrome
        # and OS scaling. Check the actual scroll container and key controls.
        compact = dict(DEMO, status=dict(DEMO["status"],
            drying=dict(DEMO["status"]["drying"], on=True, remain_min=2874)))
        page.evaluate("data => window.demoReceive(data)", compact)
        page.evaluate("() => { if (!russian) switchLanguage(); }")
        for width, height in ((1920, 1000), (1920, 940), (1666, 835), (1536, 780)):
            page.set_viewport_size({"width":width, "height":height})
            page.evaluate("() => document.fonts.ready")
            layout = page.evaluate("""() => {
                const root=document.querySelector(".layout");
                const main=document.querySelector(".main");
                const chart=q("temperature-history");
                const controls=[".camera-start-button",".camera-fullscreen","#native-camera-button",
                                "#dry-summary","#motion-note","#job-controls","#plot","#quick-controls"];
                const outside=controls.filter(sel=>{
                    const el=document.querySelector(sel), r=el.getBoundingClientRect();
                    const card=el.closest(".card").getBoundingClientRect();
                    return r.width<=0 || r.height<=0 || r.top<card.top-1 ||
                        r.bottom>card.bottom+1 || r.right>card.right+1 || r.left<card.left-1;
                });
                return {height:root.clientHeight,scroll:root.scrollHeight,
                    width:root.clientWidth,scrollWidth:root.scrollWidth,
                    chartBottom:chart.getBoundingClientRect().bottom,
                    mainBottom:main.getBoundingClientRect().bottom, outside,
                    rows:[...document.querySelectorAll(".grid > *, .machine-group > *, .analytics-row > *")]
                        .map(el=>({name:el.id||el.className,height:Math.round(el.getBoundingClientRect().height)}))};
            }""")
            assert layout["scroll"] <= layout["height"] + 1, (width,height,layout)
            assert layout["scrollWidth"] <= layout["width"] + 1, (width,height,layout)
            assert layout["chartBottom"] <= height + 1 and not layout["outside"], (width,height,layout)
            assert page.evaluate("""() => {
                const job=document.querySelector(".card-job").getBoundingClientRect();
                const camera=q("card-camera").getBoundingClientRect();
                const device=document.querySelector(".card-info").getBoundingClientRect();
                const instruments=document.querySelector(".card-temps").getBoundingClientRect();
                return job.top===camera.top && job.right<=camera.left+1 &&
                    device.bottom<=instruments.top+1 && camera.width>=job.width;
            }"""), "Mission Control layout groups print, camera and instruments"
        assert page.locator("#quick-controls").inner_text() == "Настройки управления"
        # Ready state offers existing cloud browsing, never a direct print command.
        page.evaluate("data => window.demoReceive(data)", dict(DEMO,
            status=dict(DEMO["status"], state="Ready", progress=0, file="Previous job")))
        assert page.locator("#ready-actions").is_visible()
        assert page.locator("#job-file").inner_text() == "Нет активной печати"
        assert page.locator("#motion-note").inner_text() == "Принтер не подтвердил доступность перемещения."
        assert page.locator("#card-axis .dpad-btn").first.is_disabled()
        page.evaluate("""() => {
            app.motion=true;
            app.motionAt=Date.now()-16000;
            updateMotion();
        }""")
        assert page.locator("#motion-note").inner_text() == "Статус перемещения устарел. Обновите принтер."
        assert page.locator("#card-axis .dpad-btn").first.is_disabled()
        page.evaluate("""() => {
            window.demoMessages=[];
            q("ready-actions").querySelector("button").click();
        }""")
        assert page.locator("#history-modal").is_visible()
        assert page.evaluate("() => app.historyMode === 'files'")
        page.evaluate("() => closeHistoryModal()")
        page.evaluate("data => window.demoReceive(data)", compact)
        assert not page.locator("#ready-actions").is_visible()
        assert page.locator("#motion-note").inner_text() == "Перемещение недоступно при активном задании."
        page.evaluate("() => openDeviceDiagnostics()")
        assert page.locator("#support-diagnostics").evaluate("(el) => el.open")
        page.evaluate("() => closeAccountModal()")
        if errors:
            raise RuntimeError("; ".join(errors))
        browser.close()


if __name__ == "__main__":
    main()
