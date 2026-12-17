PLUGIN_VERSION = "0.4.1"

PAGE = r"""<!doctype html>
<html lang="en" data-anysharik-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<script>
// Apply validated local preferences before the first paint.
const panelChoices = Object.freeze({
  theme:["dark","light","graphite","nebula","amber","forest","arctic"],
  density:["normal","compact"], motion:["system","reduced"],
  cameraFit:["contain","cover"], cameraInfo:["show","hide"],
  chart:["5","10","30"]
});
const panelDefaults = Object.freeze({theme:"dark",density:"normal",motion:"system",
  cameraFit:"contain",cameraInfo:"show",chart:"10"});
const panelPrefs = {...panelDefaults};
for (const key of Object.keys(panelDefaults)) {
  try {
    const saved=localStorage.getItem("anysharik."+key);
    if(panelChoices[key].includes(saved)) panelPrefs[key]=saved;
  } catch (_) {}
  document.documentElement.dataset["anysharik"+key[0].toUpperCase()+key.slice(1)]=panelPrefs[key];
}
</script>
<style>
:root {
  color-scheme: dark;
  --bg:#0b141e;
  --canvas:#0b141e;
  --fg:#e8f1fa;
  --muted:#a3b6c8;
  --accent:#27c9c4;
  --accent-fg:#062526;
  --accent-text:#7ce6df;
  --accent-soft:#27c9c41a;
  --border:#8caac31c;
  --border-strong:#8caac332;
  --panel-edge:#739cb333;
  --font:"Segoe UI Variable","Segoe UI",Roboto,Arial,sans-serif;
  --surface:#12212e;
  --surface-2:#1a2b3a;
  --surface-elevated:#23374a;
  --surface-hover:#233c4b;
  --nozzle:#ffae73;
  --bed:#58cee7;
  --ok:#69e0ab;
  --warn:#f0bb70;
  --danger:#ff8793;
  --danger-soft:#ef65751a;
  --radius-sm:8px;
  --radius-md:12px;
  --radius-lg:16px;
  --radius-xl:20px;
  --space-1:4px;
  --space-2:8px;
  --space-3:12px;
  --space-4:16px;
  --space-5:20px;
  --shadow-card:0 6px 20px #00000024,inset 0 1px #ffffff08;
  --shadow-popover:0 12px 32px #00000050;
  --shadow-modal:0 24px 80px #00000080;
  --motion-fast:160ms ease;
}
:root[data-anysharik-theme="light"] {
  color-scheme:light;
  --bg:#e7edf3;
  --canvas:#e7edf3;
  --fg:#192b3b;
  --muted:#526a7c;
  --accent:#087f81;
  --accent-fg:#ffffff;
  --accent-text:#087576;
  --accent-soft:#087f8117;
  --border:#395d781b;
  --border-strong:#395d783b;
  --panel-edge:#395d7830;
  --surface:#f9fbfd;
  --surface-2:#edf3f7;
  --surface-elevated:#e1eaf1;
  --surface-hover:#e1f1f3;
  --nozzle:#a9500e;
  --bed:#087d9a;
  --ok:#18754f;
  --warn:#85530e;
  --danger:#ac3241;
  --danger-soft:#ac324110;
  --shadow-card:0 4px 16px #2c496510,inset 0 1px #ffffffb0;
  --shadow-popover:0 12px 32px #263e5929;
  --shadow-modal:0 24px 80px #263e5944;
}
:root[data-anysharik-theme="graphite"] {
  
  --bg:#101113; --canvas:#101113; --surface:#191c20; --surface-2:#23272c;
  --surface-elevated:#30363d; --surface-hover:#30363d; --fg:#f0f3f6; --muted:#aab4bf;
  --accent:#7cb5ff; --accent-text:#a9d0ff; --accent-fg:#102136; --accent-soft:#7cb5ff1a;
  --panel-edge:#aab4bf38; --border:#aab4bf20; --border-strong:#aab4bf45;
  --nozzle:#ffb984; --bed:#79d9ff;
}
:root[data-anysharik-theme="nebula"] {
  
  --bg:#141020; --canvas:#141020; --surface:#211a31; --surface-2:#2d2441;
  --surface-elevated:#403251; --surface-hover:#403251; --fg:#f2ecff; --muted:#bcb0d2;
  --accent:#b69aff; --accent-text:#d6c6ff; --accent-fg:#25163f; --accent-soft:#b69aff1a;
  --panel-edge:#bcb0d238; --border:#bcb0d220; --border-strong:#bcb0d245;
  --nozzle:#ffbd87; --bed:#80d7ee;
}
:root[data-anysharik-theme="amber"] {
  
  --bg:#17130e; --canvas:#17130e; --surface:#241c15; --surface-2:#33271c;
  --surface-elevated:#433427; --surface-hover:#433427; --fg:#f9eee0; --muted:#c6b39a;
  --accent:#edb565; --accent-text:#ffcd8b; --accent-fg:#34200a; --accent-soft:#edb5651a;
  --panel-edge:#c6b39a38; --border:#c6b39a20; --border-strong:#c6b39a45;
  --nozzle:#ff9674; --bed:#84d2e8;
}
:root[data-anysharik-theme="forest"] {
  
  --bg:#101b18; --canvas:#101b18; --surface:#182a23; --surface-2:#22382f;
  --surface-elevated:#2d473c; --surface-hover:#2d473c; --fg:#e5f5ec; --muted:#acc7b8;
  --accent:#6bd6a3; --accent-text:#a0f1c5; --accent-fg:#092a1b; --accent-soft:#6bd6a31a;
  --panel-edge:#acc7b838; --border:#acc7b820; --border-strong:#acc7b845;
  --nozzle:#ffb17a; --bed:#82d2eb;
}
:root[data-anysharik-theme="arctic"] {
  color-scheme:light; --ok:#18754f; --warn:#85530e; --danger:#ac3241; --danger-soft:#ac324110; --shadow-card:0 4px 16px #2c496510; --shadow-modal:0 24px 80px #263e5944;
  --bg:#e8eef6; --canvas:#e8eef6; --surface:#f9fcff; --surface-2:#edf3fa;
  --surface-elevated:#dfe9f6; --surface-hover:#dfe9f6; --fg:#20364c; --muted:#526b83;
  --accent:#2863b2; --accent-text:#225ba8; --accent-fg:#ffffff; --accent-soft:#2863b21a;
  --panel-edge:#526b8338; --border:#526b8320; --border-strong:#526b8345;
  --nozzle:#a44b12; --bed:#087591;
}
* {
  box-sizing: border-box;
  scrollbar-width: thin;
  scrollbar-color: color-mix(in srgb,var(--fg) 22%,transparent) transparent;
}
*::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
*::-webkit-scrollbar-track {
  background: transparent;
}
*::-webkit-scrollbar-thumb {
  background: color-mix(in srgb,var(--fg) 22%,transparent);
  border-radius: 999px;
}
*::-webkit-scrollbar-thumb:hover {
  background: color-mix(in srgb,var(--fg) 36%,transparent);
}
html, body {
  width: 100%;
  height: 100%;
  overflow: hidden;
}
html body {
  margin: 0;
  font-variant-numeric: tabular-nums;
  background: radial-gradient(ellipse at 82% 0%,var(--accent-soft),transparent 44%),var(--canvas);
  color: var(--fg);
  font: 14px/1.45 var(--font);
}
body button, body input, body select {
  font: inherit;
  color: inherit;
}
body button {
  border: 1px solid var(--border-strong);
  background: var(--surface-2);
  border-radius: var(--radius-sm);
  padding: 7px 12px;
  cursor: pointer;
  transition: border-color var(--motion-fast), background-color var(--motion-fast), opacity var(--motion-fast), box-shadow var(--motion-fast);
  font-weight: 550;
}
body button:hover:not(:disabled) {
  filter: none;
  border-color: color-mix(in srgb,var(--accent) 55%,var(--border));
  background: var(--surface-hover);
}
body button:focus-visible, body input:focus-visible, body select:focus-visible {
  outline: 2px solid var(--accent-text);
  outline-offset: -2px;
}
body button:disabled {
  opacity: .45;
  cursor: default;
}
button.primary {
  background: var(--accent);
  border-color: var(--accent);
  color: var(--accent-fg);
  font-weight: 650;
  box-shadow: inset 0 1px #ffffff18;
}
button.primary:hover:not(:disabled) {
  filter: brightness(1.08);
  background: var(--accent);
}
button.danger {
  color: var(--danger);
  border-color: color-mix(in srgb,var(--danger) 35%,var(--border));
  background: var(--danger-soft);
}
button.danger:hover:not(:disabled) {
  background: var(--danger-soft);
  border-color: var(--danger);
}
button.danger.armed {
  background: #b82e40;
  border-color: #b82e40;
  color: #fff;
  font-weight: 600;
}
button.danger.armed:hover:not(:disabled) {
  background: #a52738;
  border-color: #a52738;
}

.layout {
  display: grid;
  grid-template-columns: clamp(222px, 16vw, 300px) minmax(0, 1fr);
  min-height: 0;
  height: 100vh;
  overflow: auto;
  align-items: start;
}
.sidebar {
  border-right: 1px solid var(--border);
  background: var(--surface);
  padding: var(--space-5) var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  position: sticky;
  top: 0;
  height: 100vh;
  min-height: 0;
}
.brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 4px 12px;
  border-bottom: 1px solid var(--border);
}
.brand-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.brand-mark {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--accent);
  color: var(--accent-fg);
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 14px;
  box-shadow: 0 2px 8px color-mix(in srgb, var(--accent) 30%, transparent);
}
.brand-name {
  font-weight: 700;
  font-size: 14px;
  letter-spacing: -.01em;
}
.brand-sub {
  font-size: 11px;
  color: var(--muted);
}
.icon-btn {
  width: 30px;
  height: 30px;
  padding: 0;
  display: inline-grid;
  place-items: center;
  border-radius: 7px;
  background: var(--surface-2);
}
.section-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: .07em;
  color: var(--muted);
  padding: 2px 6px 0;
}
.printer-list {
  grid-template-columns: minmax(0, 1fr);
  display: grid;
  gap: var(--space-2);
  overflow-y: auto;
  min-height: 0;
}
.printer-item {
  min-width: 0;
  width: 100%;
  text-align: left;
  padding: 10px 11px;
  border-radius: var(--radius-md);
  background: color-mix(in srgb,var(--surface) 72%,var(--bg));
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.printer-item:hover {
  background: var(--surface-2);
  border-color: var(--border);
}
.printer-item.selected {
  box-shadow: inset 3px 0 var(--accent),var(--shadow-card);
  background: linear-gradient(110deg, var(--accent-soft), transparent), var(--surface-2);
  border-color: color-mix(in srgb,var(--accent) 55%,var(--border));
}
.printer-item.selected.is-offline {
  box-shadow: inset 4px 0 var(--danger);
  background: color-mix(in srgb, var(--danger) 10%, var(--surface-2));
  border-color: color-mix(in srgb, var(--danger) 55%, var(--border));
}
.printer-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.printer-icon {
  flex: none;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--surface-2);
  border: 1px solid var(--border);
  display: grid;
  place-items: center;
  color: var(--muted);
  flex: none;
}
.printer-item.selected .printer-icon {
  color: var(--accent-fg);
  background: var(--accent);
  border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
}
.printer-meta {
  min-width: 0;
}
.printer-name {
  font-weight: 650;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.printer-model {
  font-size: 12px;
  color: var(--muted);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
}
.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--fg);
}
.badge.ok {
  border-color: color-mix(in srgb, var(--ok) 45%, var(--border));
  color: var(--ok);
  background: color-mix(in srgb,var(--ok) 10%,var(--surface));
}
.badge.warn {
  border-color: color-mix(in srgb, var(--warn) 45%, var(--border));
  color: var(--warn);
  background: color-mix(in srgb,var(--warn) 10%,var(--surface));
}
.badge.danger {
  border-color: color-mix(in srgb, var(--danger) 55%, var(--border));
  background: var(--danger-soft);
  color: var(--danger);
}
.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--muted);
  flex: none;
}
.dot.online { background: var(--ok); box-shadow: 0 0 0 3px color-mix(in srgb, var(--ok) 20%, transparent); }
.dot.warn { background: var(--warn); }
.dot.offline { background: var(--danger); }

.sidebar-foot {
  margin-top: auto;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  display: grid;
  gap: 8px;
}
.account-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 10px;
  text-align: left;
}
.account-btn .pill {min-width:0; color:var(--fg); gap:9px}
.account-btn svg, .account-btn .dot {flex:none}
.account-btn {border-radius:11px; background:var(--surface-2)}
.account-email {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: clamp(12px,.62vw,15px);
}

.main {
  min-width: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  padding: var(--space-4);
  gap: var(--space-3);
}
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
}
.title-wrap h1 {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -.015em;
}
.subtitle {
  margin-top: 4px;
  color: var(--muted);
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.top-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.btn-inline {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.banner {
  position: fixed;
  left: 50%;
  bottom: 24px;
  transform: translateX(-50%);
  z-index: 1500;
  display: none;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: max-content;
  max-width: min(520px, calc(100vw - 32px));
  padding: 10px 15px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border);
  background: var(--surface-elevated);
  box-shadow: var(--shadow-popover);
  font-size: 13px;
}
.banner.visible { display: flex; }
.banner.error {
  border-color: color-mix(in srgb, var(--danger) 55%, var(--border));
  background: color-mix(in srgb, var(--danger) 18%, var(--surface));
  color: var(--fg);
}
.banner.ok {
  border-color: color-mix(in srgb, var(--ok) 45%, var(--border));
  background: color-mix(in srgb, var(--ok) 14%, var(--surface));
}
.banner-close {
  border: 0;
  background: transparent;
  padding: 2px 6px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1;
}
.banner-close:hover:not(:disabled) {
  background: transparent;
  color: var(--fg);
}

.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  align-items: stretch;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 16px;
}
.card-title {
  font-size: 16px;
  font-weight: 650;
  letter-spacing: -.015em;
}
.card-job {
  background: radial-gradient(ellipse at 0% 12%,var(--accent-soft),transparent 75%),var(--surface);
  border-color: color-mix(in srgb,var(--accent) 23%,var(--border));
}
#printer-title, #camera-state, .card-head .pill:not(#mqtt-pill) {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
#camera-state { color: var(--muted); font-size: 12px; }
#connection { display: inline-flex; align-items: center; gap: 8px; }
#connection[data-tone="warn"] { color:var(--warn); }
#fan-model[data-stale="true"],#fan-aux[data-stale="true"],#fan-exhaust[data-stale="true"] { color:var(--warn); }
#connection[data-tone="warn"]::before { opacity:.45; }
#connection::before {
  content: "";
  width: 16px;
  height: 14px;
  background: linear-gradient(var(--accent) 0 0) left bottom / 4px 35% no-repeat,
              linear-gradient(var(--accent) 0 0) center bottom / 4px 65% no-repeat,
              linear-gradient(var(--accent) 0 0) right bottom / 4px 100% no-repeat;
}

.job-body {
  display: flex;
  align-items: center;
  gap: 22px;
  margin-bottom: 18px;
  flex: 1;
}
.ring-wrap {
  position: relative;
  width: 96px;
  height: 96px;
  flex: none;
  display: grid;
  place-items: center;
}
.ring {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  background: conic-gradient(var(--accent-text) 0,var(--accent) calc(var(--p, 0) * 1%),var(--surface-elevated) 0);
  display: grid;
  place-items: center;
  box-shadow: 0 0 24px color-mix(in srgb,var(--accent) 12%,transparent);
}
.ring::after {
  content: "";
  width: 76px;
  height: 76px;
  border-radius: 50%;
  background: var(--surface);
  box-shadow: inset 0 1px 5px #00000014;
}
.ring-wrap.ready .ring { background: color-mix(in srgb, var(--ok) 28%, var(--surface)); }
.ring-wrap.ready .ring-text { display: none; }
.ready-icon { display: none; }
.ring-wrap.ready .ready-icon { display: block; position: absolute; width: 47%; color: var(--ok); }
#job-badge[hidden] { display: none; }
.ring-text {
  position: absolute;
  font-size: 22px;
  font-weight: 750;
  letter-spacing: -.035em;
}
#job-preview {
  position: absolute;
  top: 11%;
  width: 73%;
  height: 55%;
  object-fit: cover;
  border-radius: 50%;
}
#job-preview:not([hidden]) + .ring-text {
  top: 63%;
  font-size: clamp(13px, 0.95vw, 20px);
}
.job-meta {
  grid-template-columns: minmax(0, 1fr);
  min-width: 0;
  flex: 1;
  display: grid;
  gap: 7px;
  justify-items: start;
}
#job-details { white-space: normal; }
.job-state {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -.035em;
}
.job-file {
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
  font-size: 13px;
}
.controls {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.controls button {
  min-width: 0;
  padding: 8px 4px;
  font-size: 12px;
  font-weight: 650;
  min-height: 34px;
}

.temp-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  flex: 1;
}
.metric-box {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
}
.metric-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.metric-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
  display: inline-flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
}
.metric-label svg {
  flex: none;
}
.card.is-offline .ace-tray {
  opacity: .55;
}
.metric-val-row {
  display: flex;
  align-items: baseline;
  gap: 3px;
  flex-wrap: wrap;
  min-width: 0;
}
.metric-val {
  font-size: 16px;
  font-weight: 720;
  letter-spacing: -.035em;
  white-space: nowrap;
}
.metric-sub {
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
}
.temp-bar {
  height: 5px;
  border-radius: 999px;
  background: var(--surface-elevated);
  overflow: hidden;
}
.temp-bar > span {
  display: block;
  height: 100%;
  width: 0%;
  border-radius: 999px;
  background: var(--accent);
  transition: width .25s ease;
}

.device-card-body {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
  min-width: 0;
}
.device-preview {
  width: 82px;
  height: 92px;
  background: transparent;
  border: 0;
  display: grid;
  place-items: center;
  color: var(--muted);
  flex: none;
}
.device-details {
  min-width: 0;
  flex: 1;
  display: grid;
  gap: 8px;
}
.device-title-row {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
  min-width: 0;
}
.device-title-row .badge {
  border-radius: 5px;
  border: 0;
  padding: 2px 8px;
}
.device-title-row .badge .dot {
  display: none;
}
.device-name {
  font-size: 15px;
  font-weight: 700;
  max-width: 100%;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.device-kv {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 4px 14px;
  align-items: center;
  min-width: 0;
  font-size: 12px;
}
.device-kv .k {
  color: var(--muted);
  white-space: nowrap;
}
.device-kv .v {
  font-weight: 600;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.card-info {
  position: relative;
  overflow: visible;
}
.more-btn {
  border: 0;
  background: transparent;
  width: 28px;
  height: 28px;
  padding: 0;
  border-radius: 6px;
  color: var(--muted);
  display: inline-grid;
  place-items: center;
}
.more-btn:hover:not(:disabled) {
  border: 0;
  background: var(--surface-2);
  color: var(--fg);
}
.device-menu {
  position: absolute;
  top: 44px;
  right: 16px;
  min-width: 176px;
  background: var(--surface-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 6px;
  box-shadow: var(--shadow-popover);
  display: none;
  z-index: 30;
}
.device-menu.open {
  display: grid;
  gap: 2px;
}
.device-menu button {
  width: 100%;
  text-align: left;
  border: 0;
  background: transparent;
  padding: 7px 10px;
  border-radius: 7px;
  font-size: 12px;
}
.device-menu button:hover:not(:disabled) {
  background: var(--surface-2);
}
.device-menu hr {
  border: 0;
  border-top: 1px solid var(--border);
  margin: 4px 2px;
}
.device-dots {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 8px;
}
.device-dot-btn {
  width: 6px;
  height: 6px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: var(--border);
}
.device-dot-btn.active {
  background: var(--fg);
}
.device-slide-nav {
  width: 26px;
  height: 26px;
  padding: 0;
  border-radius: 50%;
  border: 0;
  background: var(--surface-2);
  color: var(--muted);
  display: inline-grid;
  place-items: center;
  flex: none;
}
.copy-btn {
  border: 0;
  background: transparent;
  padding: 2px 4px;
  color: var(--muted);
  display: inline-flex;
  align-items: center;
  vertical-align: middle;
}
.copy-btn:hover:not(:disabled) {
  border: 0;
  background: var(--surface-2);
  color: var(--fg);
}
.modal.wide {
  max-width: 680px;
}
.modal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}
.modal-head h2 {
  margin: 0;
}
.details-grid {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}
.details-stats {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 12px 14px;
  display: grid;
  gap: 8px;
  font-size: 12px;
}
.details-stats .stat-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
.details-stats .k { color: var(--muted); }
.details-stats .v { font-weight: 600; }
.details-kv {
  display: grid;
  grid-template-columns: 120px minmax(0, 1fr);
  gap: 12px 14px;
  align-items: center;
  font-size: 13px;
}
.details-kv .k { color: var(--muted); }
.details-kv .v { font-weight: 600; word-break: break-all; }
.fw-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px 16px;
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 12px;
}
@media (max-width: 680px) {
  .details-grid { grid-template-columns: 1fr; }
}

.empty-box {
  border: 1px dashed var(--border);
  border-radius: var(--radius-md);
  padding: 20px 12px;
  text-align: center;
  color: var(--muted);
  font-size: 13px;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,.52);
  display: none;
  place-items: center;
  padding: 16px;
  z-index: 20;
}
.modal-backdrop.open { display: grid; }
.modal {
  width: 100%;
  max-width: 400px;
  max-height: calc(100vh - 32px);
  overflow-y: auto;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xl);
  padding: var(--space-5);
  box-shadow: var(--shadow-modal);
}
.modal h2 {
  margin: 0 0 6px;
  font-size: 20px;
  letter-spacing: -.025em;
  font-weight: 650;
}
.modal p {
  margin: 0 0 14px;
  color: var(--muted);
  font-size: 13px;
}
.field {
  display: grid;
  gap: 5px;
  margin-bottom: 12px;
}
.field label {
  font-size: 12px;
  color: var(--muted);
}
.field input {
  width: 100%;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--surface-2);
  outline: none;
}
.field input:focus {
  border-color: var(--accent);
}
.modal-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-top: 14px;
}
.modal-right {
  display: flex;
  gap: 8px;
}

.wb-tabs {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
}
.wb-tab {
  font-size: 15px;
  font-weight: 600;
  color: var(--fg);
  padding: 4px 2px;
  letter-spacing: .02em;
}
.printer-status-tag {
  font-size: 11px;
  font-weight: 600;
  color: var(--ok);
  white-space: nowrap;
}
.printer-status-tag.offline { color: var(--danger); }
.control-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  flex: 1;
}
.control-tile {
  background: linear-gradient(145deg,color-mix(in srgb,var(--fg) 3%,transparent),transparent 65%),var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 9px 10px;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  gap: 6px;
  min-width: 0;
  overflow: hidden;
  cursor: pointer;
}
.control-tile:hover {
  border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
}
.inline-val {
  cursor: text;
  border-radius: 5px;
  padding: 1px 3px;
  margin: -1px -3px;
}
.inline-val:hover {
  background: rgba(255, 255, 255, 0.06);
}
.inline-num-input {
  width: 64px;
  padding: 2px 6px;
  border-radius: 5px;
  border: 1px solid var(--accent);
  background: var(--bg);
  color: var(--fg);
  font-size: 14px;
  font-weight: 700;
  outline: none;
}
.ctrl-modal-grid {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  gap: 20px;
  align-items: center;
}
.ctrl-rows {
  display: grid;
  gap: 10px;
}
.ctrl-row {
  display: grid;
  grid-template-columns: 120px minmax(0, 1fr);
  align-items: center;
  gap: 10px;
}
.ctrl-input-wrap {
  display: flex;
  align-items: center;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.ctrl-input-wrap:focus-within {
  border-color: var(--accent);
}
.ctrl-input-wrap input {
  width: 100%;
  border: 0;
  background: transparent;
  padding: 7px 10px;
  outline: none;
  min-width: 0;
}
.ctrl-hint {
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
  padding-right: 8px;
}
.ctrl-unit {
  padding: 7px 10px;
  background: rgba(255, 255, 255, 0.04);
  border-left: 1px solid var(--border);
  font-size: 12px;
  color: var(--muted);
}
@media (max-width: 680px) {
  .ctrl-modal-grid { grid-template-columns: 1fr; }
}
.control-tile .metric-val { font-size: 15px; }
.control-tile .metric-sub { font-size: 11px; }
.seg-tabs {
  display: flex;
  gap: 6px;
  padding-left: 10px;
}
.seg-tab {
  border: 0;
  background: transparent;
  padding: 7px 14px;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
  border-radius: 8px 8px 0 0;
}
.seg-tab.active {
  color: var(--fg);
  background: var(--surface-2);
}
.seg-tab.locked {
  opacity: .55;
  cursor: not-allowed;
}
.ace-tray {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 16px 12px 12px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}
.spool-slot {
  border: 0;
  background: transparent;
  padding: 4px 2px;
  border-radius: var(--radius-md);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
}
.spool-slot:hover:not(:disabled) {
  background: var(--surface-hover);
}
.spool-drum {
  width: 44px;
  height: 58px;
  border-radius: 8px;
  position: relative;
  background:
    linear-gradient(180deg,#0006,#fff4 18%,transparent 40%,#0004 85%,#0008),
    repeating-linear-gradient(90deg,#fff3 0 1px,#0002 1px 2px,transparent 2px 3px),
    var(--spool-color,#2f3532);
  border-block: 4px solid var(--surface-2);
}
.spool-drum:not(.empty)::before, .spool-drum:not(.empty)::after {
  content:"";
  position:absolute;
  inset:-4px auto -4px 0;
  width:15%;
  border-radius:38% / 10%;
  background:linear-gradient(180deg,#535e6b,#b9c4cf 18%,#727f8d 46%,#414c59 90%,#29313c);
  box-shadow:inset 1px 0 #fff5,0 0 5px #0006;
}
.spool-drum:not(.empty)::after {left:auto;right:0}
.spool-drum.empty {
  background:
    linear-gradient(90deg, rgba(120,126,136,.6) 0 18%, transparent 18% 82%, rgba(120,126,136,.6) 82% 100%),
    linear-gradient(180deg, transparent 0 28%, rgba(160,166,176,.35) 28% 72%, transparent 72% 100%);
  border-color: transparent;
  opacity: .55;
}
.spool-type {
  font-size: 11px;
  color: var(--fg);
}
.spool-num {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--surface-elevated);
  font-size: 10px;
  color: var(--muted);
  display: grid;
  place-items: center;
}
.drying-sep {
  border-top: 1px dashed var(--border);
  padding-top: 10px;
  display: grid;
  gap: 8px;
}
.drying-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--fg);
}
.dry-left {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.dry-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  background: color-mix(in srgb,var(--warn) 12%,transparent);
  color: var(--warn);
  font-size: 11px;
  font-weight: 600;
}
.switch {
  flex: none;
  width: 36px;
  height: 20px;
  border-radius: 999px;
  border: 0;
  padding: 2px;
  background: var(--surface-elevated);
  display: inline-flex;
  align-items: center;
  transition: background-color .15s ease;
}
.switch.on, .switch.on:hover:not(:disabled) {
  background: var(--accent);
}
.switch-knob {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #fff;
  transition: transform .15s ease;
}
.switch.on .switch-knob {
  transform: translateX(16px);
}
.dry-summary {
  width: 100%;
  border: 1px solid var(--border);
  background: var(--surface-2);
  border-radius: var(--radius-md);
  padding: 9px 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  text-align: left;
  font-size: 12px;
}
.mat-modal-grid {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}
.swatch-grid {
  display: grid;
  grid-template-columns: repeat(7, 28px);
  gap: 10px;
  margin-top: 10px;
}
.swatch {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  padding: 0;
  border: 2px solid rgba(255,255,255,0.18);
}
.swatch.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--bg);
}
.preset-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 10px 0 14px;
}
.preset-chip {
  border: 0;
  border-radius: 999px;
  padding: 6px 14px;
  font-size: 12px;
  background: var(--surface-2);
  color: var(--muted);
}
.preset-chip.active {
  background: color-mix(in srgb, var(--accent) 22%, var(--surface-2));
  color: var(--accent-text);
  font-weight: 600;
}
@media (max-width: 680px) {
  .mat-modal-grid { grid-template-columns: 1fr; }
}
.select-wrap {
  position: relative;
}
.select-trigger {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 11px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--fg);
  text-align: left;
}
.select-menu {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  max-height: 220px;
  overflow-y: auto;
  background: var(--surface-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 5px;
  box-shadow: var(--shadow-popover);
  display: none;
  z-index: 40;
}
.select-menu.open {
  display: grid;
  gap: 2px;
}
.select-opt {
  width: 100%;
  border: 0;
  background: transparent;
  padding: 7px 10px;
  border-radius: 6px;
  text-align: left;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.select-opt:hover:not(:disabled) {
  background: var(--surface-2);
}
.select-opt.active {
  background: var(--surface-2);
  font-weight: 600;
}
.step-switch {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  background: var(--surface-2);
  border-radius: 999px;
  padding: 3px;
  margin-bottom: 14px;
}
.step-btn {
  border: 0;
  background: transparent;
  border-radius: 999px;
  padding: 5px 8px;
  font-size: 12px;
  color: var(--muted);
}
.step-btn.active {
  background: var(--accent);
  color: var(--accent-fg);
  font-weight: 600;
}
.axis-stage {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex: 1;
}
.axis-col {
  display: grid;
  gap: 10px;
}
.axis-circle-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  padding: 0;
  display: grid;
  place-items: center;
}
.dpad {
  position: relative;
  width: 112px;
  height: 112px;
  border-radius: 50%;
  background: var(--surface-2);
  border: 1px solid var(--border);
  display: grid;
  place-items: center;
  box-shadow: inset 0 2px 6px #00000012;
}
.dpad-btn {
  position: absolute;
  border: 0;
  background: transparent;
  width: 28px;
  height: 28px;
  padding: 0;
  font-size: 11px;
  font-weight: 600;
  color: var(--muted);
  display: grid;
  place-items: center;
}
.dpad-n { top: 6px; left: 50%; transform: translateX(-50%); }
.dpad-s { bottom: 6px; left: 50%; transform: translateX(-50%); }
.dpad-w { left: 6px; top: 50%; transform: translateY(-50%); }
.dpad-e { right: 6px; top: 50%; transform: translateY(-50%); }
.dpad-home {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  padding: 0;
  background: var(--surface);
  display: grid;
  place-items: center;
}
.z-rail {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 18px;
  padding: 4px;
  display: grid;
  gap: 4px;
}
.z-rail button {
  width: 46px;
  height: 30px;
  border: 0;
  background: transparent;
  padding: 0;
  border-radius: 50%;
  font-size: 11px;
  font-weight: 600;
}
.axis-hint {
  margin-top: 10px;
  font-size: 11px;
  color: var(--muted);
  line-height: 1.4;
}
.dashboard-tools, .legend, .chart-range {display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.dashboard-tools > div {flex:1;display:flex;align-items:center;gap:6px 16px;flex-wrap:wrap}
.diagnostics { position: relative; }
.diagnostics button {
  width: 22px; height: 22px; padding: 0; border-radius: 50%;
  font-weight: 700; color: var(--muted);
}
#mqtt-detail {
  display: none; position: absolute; top: 100%; left: 0; z-index: 20;
  width: min(320px, 80vw); padding: 12px; border-radius: 10px;
  color: var(--fg); background: var(--surface-2); box-shadow: 0 6px 20px #0005;
}
.diagnostics:is(:hover,:focus-within) #mqtt-detail { display: block; }
@media (max-width: 1180px) {
  .dashboard-tools > div { position: relative; column-gap: 8px; }
  .diagnostics { position: static; }
  #mqtt-detail { max-width: 100%; }
}
#connection-note {color:var(--muted);font-size:12px}
#camera-state.live { color: var(--ok); font-weight: 600; }
#camera-state.live::before {
  content:""; display:inline-block; width:.55em; height:.55em; margin-right:.5em;
  background:currentColor; border-radius:50%; box-shadow:0 0 8px currentColor;
}
.camera-stage {
  position: relative;
  width: min(100%, calc(34vh * 16 / 9));
  aspect-ratio: 16 / 9;
  margin: auto;
  flex: none;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--surface-2);
  border: 1px solid var(--border);
}
.camera-stage:fullscreen { width: 100%; height: 100%; aspect-ratio: auto;
}
.camera-stage:fullscreen::backdrop { background:var(--canvas); }
.camera-stage.connecting:has(video[hidden])::before {
  content: "";
  position: absolute;
  inset: 0;
  margin: auto;
  transform: translateY(-35%);
}
#camera-video {position:absolute;inset:0;display:block;width:100%;height:100%;object-fit:contain;background:var(--surface-2)}
#camera-video[hidden] {display:none}
.native-camera-row {display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding-top:8px;font-size:12px;color:var(--muted)}
.native-camera-row button {font-size:12px;}
.camera-hint {
  position:absolute; top:calc(50% + clamp(16px,1vw,26px)); left:50%;
  transform:translateX(-50%); color:var(--muted); white-space:nowrap;
  font-size:clamp(12px,.68vw,17px);
}
#camera-video:not([hidden]) + .camera-hint, .camera-stage.connecting .camera-hint {display:none}
#camera-button.cam-overlay {position:absolute;left:16px;bottom:16px;z-index:2;width:42px;height:42px;padding:0;border-radius:50%;background:var(--accent);color:var(--accent-fg);font-size:0;box-shadow:var(--shadow-card)}
#camera-button.cam-overlay.stop {background:var(--surface-elevated);color:var(--danger);border-color:var(--danger)}
#camera-button.cam-overlay::after {content:"▶";font-size:14px}
#camera-button.cam-overlay.stop::after {content:"■";font-size:13px}
.camera-fullscreen {position:absolute;right:16px;bottom:16px;z-index:2;width:42px;height:42px;padding:0;border-radius:50%;background:var(--surface-elevated);color:var(--fg)}
.temperature-history {position:relative}
#sample-tip {
  position:absolute; z-index:2; pointer-events:none; white-space:pre-line;
  padding:8px 12px; border:1px solid var(--border);
  border-radius: var(--radius-sm);
  color:var(--fg);
  background: var(--surface-elevated);
  box-shadow: var(--shadow-popover);
  font-size:clamp(12px,.65vw,16px);
}
#plot {cursor:crosshair}
.temperature-history {gap:6px;flex:1 0 auto}
.temperature-history .card-head {margin-bottom:0;flex-wrap:wrap}
.temperature-history .legend {margin-right:auto;margin-left:8px}
.legend span::before {content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:currentColor;margin-right:6px}
.chart-range {justify-content:space-between;font-size:clamp(12px,.75vw,16px);color:var(--muted)}
#plot {width:100%;contain:size;height:0;min-height:86px;flex:1 0 86px;margin:4px 0}
.legend {font-size:12px}
#legend-nozzle {color:var(--nozzle)}
#legend-bed {color:var(--bed)}
#bar-nozzle {background:var(--nozzle)}
#bar-bed {background:var(--bed)}
#card-axis .step-switch {display:flex}
#card-axis .step-btn {flex:1}
#card-axis button:disabled {opacity:.45;cursor:not-allowed}
#card-materials .ace-tray {flex:1;align-items:center}
#card-materials .spool-slot {min-width:0}
.external .card-head .pill {display:none}
.external .ace-tray {grid-template-columns:1fr; margin:0; padding:8px}
.external .spool-slot {
  display:grid; grid-template-columns:auto auto; align-content:center; justify-content:center;
  gap:4px clamp(16px,2vw,48px); height:100%; text-align:left;
}
.external .spool-drum {
  grid-row:1 / 3; width:clamp(64px,5vw,128px); height:auto; aspect-ratio:4/5;
  border-radius:14%; box-shadow:inset 0 2px #fff3,0 6px 12px #0002;
}
.external .spool-type {align-self:end; font-size:clamp(20px,1.3vw,32px); font-weight:650}
.external-label {align-self:start; color:var(--muted); font-size:clamp(12px,.7vw,17px)}
#speed-mode-group {display:flex;gap:4px;background:var(--surface-2);border-radius:999px;padding:3px}
#card-axis .axis-stage {justify-content:center;gap:clamp(24px,3vw,72px)}
.dpad-btn, .z-rail button {
  border-radius:9px;
  color:var(--fg);
  background:var(--surface);
  box-shadow:inset 0 1px #ffffff12,0 1px 3px #0002;
}
.dpad-btn {border-radius:50%}
.dpad-btn:active:not(:disabled), .z-rail button:active:not(:disabled) {background:var(--accent);color:var(--accent-fg)}
.dpad-home {background:var(--accent);color:var(--accent-fg)}
#card-axis .axis-hint {line-height:1.4}
.card-title,.control-tile .metric-label {white-space:normal}
@media (max-width: 1499px), (max-height: 900px) {
  .main {padding:12px;gap:8px}
  .grid {gap:12px}
  #speed-mode-group {padding:2px;gap:2px}
  #speed-mode-group button {padding:4px 7px}
  .card {padding:14px}
  .card-head {margin-bottom:10px}
  .job-body {gap:12px;margin-bottom:12px}
  .control-tile {padding:8px}
  .step-switch {margin-bottom:8px}
  .ace-tray {padding:8px;margin-bottom:8px}
  .spool-slot {gap:4px}
  .job-meta {gap:4px}
  .controls {gap:4px}
  .controls button {font-size:11px;gap:3px}
  .control-tile .metric-label {gap:3px}
  .control-tile .metric-val-row {gap:1px}
  .control-tile .metric-sub {font-size:10px}
}
@media (max-width: 1180px) {
  .grid {grid-template-columns:repeat(2,minmax(0,1fr))}
  .layout {height:100vh;min-height:0;overflow:auto;align-items:start}
  .sidebar {min-width:0;height:100vh;position:sticky;top:0}
  .temperature-history {flex:none}
  #plot {flex:none;height:130px}
}
@media (max-width: 860px) {
  .layout {grid-template-columns:minmax(0,1fr)}
  .sidebar {border-right:0;border-bottom:1px solid var(--border);position:static;height:auto;padding:12px;gap:8px}
  .printer-list {max-height:140px}
  .grid {grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr))}
}
@media (max-width: 370px), (min-width:861px) and (max-width:940px), (min-width:1181px) and (max-width:1270px) {
  .control-grid {grid-template-columns:repeat(2,minmax(0,1fr))}
  .controls {grid-template-columns:1fr 1fr}
  .controls .danger {grid-column:1/-1}
}
@media (min-width:1500px) and (min-height:901px) {
  .main {padding:24px;gap:18px}
  .grid {gap:18px;grid-template-rows:repeat(2,minmax(29vh,auto))}
  .card {padding:clamp(18px,1.25vw,32px)}
  .card .card-title,.dashboard-tools b {font-size:clamp(16px,1vw,23px)}
  .card .metric-label,.card .pill,.card .axis-hint,.legend,.card .step-btn,.card .job-file,
  .card:not(.external) .spool-type,.card .seg-tab,.card .btn-inline,.card #last-update,#connection-note,#card-camera {
    font-size:clamp(13px,.72vw,17px)
  }
  .card .metric-val,.ring-text {font-size:clamp(19px,1.25vw,32px)}
  .card #light-state {font-size:18px}
  .card .job-state {font-size:clamp(24px,1.5vw,38px)}
  .control-tile {padding:16px}
  .ring-wrap,.ring {width:clamp(112px,7vw,180px);height:clamp(112px,7vw,180px)}
  .ring:after {width:80%;height:80%}
  .job-body {gap:clamp(20px,2vw,50px)}
}
@media (min-width:1900px) and (min-height:1000px) {
  .layout {grid-template-columns:320px minmax(0,1fr)}
  .grid {grid-template-rows:repeat(2,minmax(31vh,auto))}
  .sidebar .printer-name,.sidebar .wb-tab {font-size:17px}
  .sidebar .printer-model,.sidebar .pill {font-size:14px}
  .sidebar .printer-item {padding:20px 12px}
  .axis-stage {zoom:1.45}
  .card:not(.external) .spool-drum {zoom:1.4}
  .control-tile .metric-label svg, .switch, .camera-stage button {zoom:1.25}
  .control-grid {gap:12px}
  .control-tile {padding:14px;gap:8px}
  .control-tile .metric-label {min-height:1.5em}
  .control-tile .metric-label + div {min-height:clamp(28px,1.85vw,46px);align-items:center}
  .card #light-state {font-size:clamp(18px,1vw,22px)}
  .card #camera-state, .chart-range, .card .metric-sub {font-size:clamp(14px,.68vw,17px)}
  .step-btn {padding:7px 14px}
  .card .metric-label {gap:8px}
  .card .metric-val-row {gap:6px}
  .card-info .device-card-body {zoom:1.15}
  .card .badge,.card .device-kv,#job-details {font-size:14px}
}
@media (min-width:2200px) and (min-height:1200px) {
  .axis-stage {zoom:1.8}
  .switch {zoom:1.5}
  .control-tile {padding:18px;gap:10px}
  .card-info .device-card-body {zoom:1.3}
  #device-slide-icon {width:clamp(108px,5.6vw,160px);height:auto;aspect-ratio:96/108}
  .device-card-body {gap:24px}
  .device-kv {row-gap:8px}
  .job-body:has(.ready) {padding-inline:4%;gap:clamp(32px,3vw,80px)}
  .job-body:has(.ready) .job-meta {gap:12px}
  .job-body:has(.ready) .ring-wrap, .job-body .ready .ring {width:clamp(180px,8vw,240px);height:auto;aspect-ratio:1}
}
#history-modal .modal {
  max-width: 1240px;
  width: min(94vw,1240px);
  height: min(82vh,840px); max-height:calc(100vh - 32px); display:flex; flex-direction:column; overflow:hidden;
  padding: clamp(16px,1.4vw,24px); }
#history-modal .modal-head { flex:none; margin-bottom:6px; }
#history-modal .modal-head h2 {
  font-size: 23px; 
  letter-spacing: -.025em;
}
#history-modal .modal-head .banner-close { font-size:22px; min-width:32px; min-height:32px; }
#history-modal p { flex:none; margin-bottom:12px; }
.history-filters { display:flex; gap:10px; flex-wrap:wrap; align-items:end; margin-bottom:12px; flex:none; }
.history-filters label { flex:1 1 150px; display:grid; gap:4px; color:var(--muted); font-size:12px; min-width:0; }
.history-filters input,.history-filters select { width:100%; min-width:0; padding:8px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm); color:var(--fg);
  background: var(--surface-2); font:inherit; 
  min-height: 36px;
  font-size: 13px;
}
.history-scroll { flex:1; min-height:0; overflow:auto; border:1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface); }
.history-table { width:100%; min-width:560px; table-layout:fixed; border-collapse:separate; border-spacing:0; text-align:left; }
.history-table th { position:sticky; top:0; z-index:1; padding:12px;
  background: var(--surface-elevated); color:var(--muted); font-weight:600;
  font-size: 12px; }
.history-table td {
  padding: 13px 12px; border-top:1px solid var(--border); vertical-align:middle; overflow-wrap:anywhere; }
.history-table tr:hover td {
  background: var(--surface-hover); }
.history-name { font-weight:600; }
.history-meta { color:var(--muted);
  font-size: 13px; }
.history-state { display:inline-block;
  padding: 5px 9px; border:1px solid var(--border);
  border-radius: 999px; font-size:12px; color:var(--muted); 
  font-weight: 600;
}
.history-state.completed { color:var(--ok); 
  background: color-mix(in srgb,var(--ok) 10%,transparent);
}
.history-state.stopped { color:var(--danger); 
  background: var(--danger-soft);
}
.history-state.printing,.history-state.paused {
  color: var(--accent-text); 
  background: var(--accent-soft);
}
.history-toolbar { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-top:12px; flex:none; }
.history-toolbar .history-page { margin-inline:auto; color:var(--muted); }
#history-count { color:var(--muted); font-size:12px; }
.history-file-actions { display:flex; flex-wrap:wrap;
  gap: 6px;
  margin-top: 10px; align-items:center; }
.history-file-actions button {
  padding: 6px 10px;
  font-size: 12px; 
  min-height: 30px;
}
.history-delete-warning { flex-basis:100%; font-size:12px; color:var(--danger); 
  background: var(--danger-soft);
  border: 1px solid color-mix(in srgb,var(--danger) 28%,var(--border));
  border-radius: var(--radius-sm);
  padding: 8px 10px;
}
#history-notice { margin-top:8px; color:var(--muted);
  font-size: 13px; 
  padding: 9px 12px;
  background: var(--surface-2);
  border-radius: var(--radius-sm);
}
#history-notice:empty { display:none; }
#cloud-upload-button[hidden],#cloud-upload-input[hidden],#history-search-all[hidden],#history-search-exit[hidden],#history-page-label[hidden] { display:none; }
.history-print-confirm { flex-basis:100%; display:flex; align-items:flex-start; gap:6px; font-size:12px;
  color: var(--fg); 
  background: var(--accent-soft);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
}
.history-print-confirm input { flex:none; }
.history-print-options { flex-basis:100%; display:grid; gap:5px; padding:8px 10px; border:1px solid var(--border); border-radius:var(--radius-sm); }
.history-print-options label { display:flex; align-items:center; gap:6px; font-size:12px; font-weight:400; color:var(--fg); }
.history-print-options input { flex:none; }
.history-file-actions select { max-width:100%; min-width:0; }
.history-storage { flex:none; margin-bottom:12px;
  padding: 14px 16px; border:1px solid var(--border);
  border-radius: var(--radius-md);
  background: linear-gradient(110deg,var(--accent-soft),transparent 65%),var(--surface-2); }
.history-storage[hidden],.history-storage-track[hidden] { display:none; }
.history-storage-label { display:flex; flex-wrap:wrap; justify-content:space-between; gap:4px 12px; color:var(--muted); font-size:12px; }
.history-storage-track {
  height: 7px; border-radius:5px;
  background: var(--surface-elevated); overflow:hidden; margin-top:7px; }
.history-storage-fill { height:100%;
  background: linear-gradient(90deg,var(--accent),var(--accent-text)); width:0; 
  border-radius: 999px;
}
.history-storage-fill.full { background:var(--warn); }
.history-file-details { display:flex; flex-wrap:wrap; gap:4px 10px;
  font-size: 12px; font-weight:400; margin-top:5px; color:var(--muted); 
  line-height: 1.55;
}
.history-file-cell { display:flex; align-items:flex-start; gap:12px; }
.history-file-text { min-width:0; flex:1; overflow-wrap:anywhere; 
  font-size: 14px;
}
.history-file-preview {
  width: 76px;
  height: 76px; flex:none; display:grid; place-items:center;
  border-radius: var(--radius-md); border:1px solid var(--border);
  background: radial-gradient(ellipse at 50% 30%,var(--surface-elevated),var(--surface-2)); color:var(--muted); overflow:hidden; }
.history-file-preview svg { width:24px; height:24px; opacity:.65; }
.history-file-preview img { width:100%; height:100%; object-fit:contain; }
#history-modal[data-mode="history"] .history-file-preview { width:44px; height:44px; }
.history-filters .history-order { flex:0 1 190px; }
@media(max-width:600px) {
  #history-modal .modal { width:100%; height:calc(100vh - 32px); padding:12px; }
  .history-filters { gap:6px; }
  .history-filters label { flex-basis:100px; }
  .history-table th,.history-table td { padding:8px; }
}
/* Shared component variants */
body select, body select option { background:var(--surface-2); color:var(--fg); }
input[type="checkbox"] { accent-color:var(--accent); }
.dashboard-tools { padding:2px 0 10px; border-bottom:1px solid var(--border); }
.sidebar .brand { padding:0 3px var(--space-3); }
.sidebar .brand-name { font-size:17px; letter-spacing:-.03em; }
.sidebar .brand-mark { width:34px; height:34px; border-radius:var(--radius-md); }
.sidebar .wb-tabs { border-bottom:0; padding:0 3px; }
.sidebar .wb-tab { font-size:12px; color:var(--muted); font-weight:600; }
@media (max-width:860px) {
  .sidebar .brand { padding-bottom:6px; }
}
.dashboard-tools > button,.history-toolbar > button,.modal-actions button { min-height:34px; }
.dashboard-tools > button:not(#language) { padding-inline:14px; }
#language { min-width:38px; }
#connection { font-size:clamp(16px,1vw,22px); letter-spacing:-.02em; }
#card-camera .camera-stage { box-shadow:inset 0 0 0 1px var(--border); }
#legend-nozzle { color:color-mix(in srgb,var(--nozzle) 75%,var(--fg)); }
#legend-bed { color:color-mix(in srgb,var(--bed) 75%,var(--fg)); }
.history-table col:nth-child(1) { width:40%; }
.history-table col:nth-child(2) { width:22%; }
.history-table col:nth-child(3) { width:23%; }
.history-table col:nth-child(4) { width:15%; }
#history-modal[data-mode="files"] .history-table col:nth-child(1) { width:52%; }
#history-modal[data-mode="files"] .history-table col:nth-child(2) { width:13%; }
#history-modal[data-mode="files"] .history-table col:nth-child(3) { width:22%; }
#history-modal[data-mode="files"] .history-table col:nth-child(4) { width:13%; }

.history-file-actions select { border:1px solid var(--border-strong); border-radius:var(--radius-sm); padding:6px; }
#auth-gate > div { box-shadow:var(--shadow-modal) !important; border-radius:var(--radius-xl) !important; }
.modal-backdrop.open .modal { animation:modal-enter var(--motion-fast) both; }
@keyframes modal-enter { from { opacity:0; transform:translateY(6px); } to { opacity:1; transform:none; } }
@media (max-width:860px) {
  .main { min-height:0; }
}
@media (max-width:600px) {
  .history-file-preview { width:52px; height:52px; }
  .history-file-cell { gap:8px; }
  .dashboard-tools > button { padding-inline:9px; }
}
@media (prefers-reduced-motion: reduce) {
  *,*::before,*::after { animation-duration:0.01ms !important; transition-duration:0.01ms !important; }
}
/* Native Orca defaults are injected late. Component-specific selectors keep
   secondary actions neutral without removing the host stylesheet. */
body button:not(:disabled):active { box-shadow:inset 0 1px 3px #00000018; }
body .banner-close { border:0; background:transparent; color:var(--muted); padding:0; width:30px; height:30px; font-size:22px; display:grid; place-items:center; border-radius:var(--radius-sm); }
body .banner-close:hover:not(:disabled) { background:var(--surface-2); color:var(--fg); }
.card { border-color:var(--panel-edge); box-shadow:var(--shadow-card),0 6px 22px #0000000c; }
.card-job { border-color:color-mix(in srgb,var(--accent) 32%,var(--panel-edge)); }
.sidebar { background:var(--surface); border-color:var(--panel-edge); }
.control-tile { border-color:var(--panel-edge); }
.dashboard-tools > button { border-radius:var(--radius-sm); }
#files-button { color:var(--accent-text); background:var(--accent-soft); border-color:color-mix(in srgb,var(--accent) 35%,var(--panel-edge)); }
#language { color:var(--muted); }
.history-scroll { border-color:var(--panel-edge); }
.history-table { border-collapse:separate; }
.history-table th,.history-table td { border-bottom:0; }
.history-table th { letter-spacing:.015em; }
.history-table td { border-top:1px solid var(--panel-edge); }
.history-table tbody tr:first-child td { border-top:0; }
.history-table tbody tr:nth-child(even) td { background:color-mix(in srgb,var(--surface) 60%,var(--surface-2)); }
.history-table tbody tr:hover td { background:var(--surface-hover); }
.history-file-preview { border-color:var(--panel-edge); }
.history-file-details span { padding:3px 7px; background:var(--surface-2); border-radius:5px; }
#history-modal .history-table th { font-size:13px; }
#history-modal .history-name { font-size:15px; }
#history-modal .history-meta { font-size:14px; font-variant-numeric:tabular-nums; }
#history-modal .history-file-text { font-size:15px; line-height:1.45; }
#history-modal .history-file-details { font-size:13px; gap:5px; }
#history-modal .history-file-actions button { min-height:34px; font-size:13px; }
#history-modal .history-storage-label,#history-modal .history-page,#history-modal #history-count { font-size:13px; }
#history-modal .history-table td { vertical-align:middle; }
#history-modal[data-mode="files"] .history-table td { vertical-align:top; }
#history-modal[data-mode="files"] .history-meta { padding-top:16px; }
#history-modal[data-mode="files"] .history-state { margin-top:3px; }
@media (max-width:600px) {
  #history-modal .history-file-text,#history-modal .history-name,#history-modal .history-meta { font-size:13px; }
  #history-modal .history-file-details { font-size:12px; }
}
.history-toolbar { border-top:1px solid var(--panel-edge); padding-top:12px; }
.history-filters label { font-size:13px; }
body .history-filters input,body .history-filters select { min-height:38px; border-radius:var(--radius-sm); background:var(--surface-2); padding:8px 10px; }
body .history-filters input:focus,body .history-filters select:focus { outline:2px solid var(--accent-text); outline-offset:-2px; }
#history-modal[data-mode="files"] .history-filters label:first-child { flex:2 1 220px; }
#history-modal[data-mode="files"] .history-filters #history-format-filter { flex:1 1 130px; }
#history-modal[data-mode="files"] .history-filters .history-order { flex:1 1 160px; }
.modal-head { gap:12px; }
.modal-actions { border-top:1px solid var(--panel-edge); padding-top:14px; flex-wrap:wrap; }
.modal .modal-head h2 { margin:0; }
.modal.material-dialog { max-width:760px; }
.material-dialog .mat-modal-grid { grid-template-columns:220px minmax(0,1fr); gap:24px; }
.material-preview-panel { display:flex; flex-direction:column; align-items:center; justify-content:center; padding:24px 12px; background:var(--surface-2); border:1px solid var(--panel-edge); border-radius:var(--radius-lg); }
#mat-preview-drum { width:80px; height:104px; margin:0 auto 14px; }
#mat-preview-type { font-size:18px; }
.material-feed-actions { display:flex; flex-wrap:wrap; justify-content:center; gap:8px; margin-top:14px; }
.material-color-field { margin-top:16px; }
.material-color-field .swatch-grid { grid-template-columns:repeat(auto-fit,36px); gap:12px; }
.material-color-field .swatch { width:36px; height:36px; position:relative; border:1px solid var(--border-strong); }
.material-color-field .swatch.active { outline:2px solid var(--accent-text); outline-offset:3px; box-shadow:none; }
.material-color-field .swatch.active::after { content:"✓"; position:absolute; inset:0; display:grid; place-items:center; color:white; font-size:17px; font-weight:700; text-shadow:0 1px 3px #000,0 0 3px #000; }
.material-dialog .select-trigger { min-height:40px; }
.modal.account-dialog { max-width:520px; }
.account-profile { display:flex; align-items:center; gap:14px; padding:14px; margin-bottom:16px; border-radius:var(--radius-md); background:var(--surface-2); border:1px solid var(--panel-edge); }
.account-avatar { flex:none; width:46px; height:46px; display:grid; place-items:center; border-radius:var(--radius-md); color:var(--accent-text); background:var(--accent-soft); }
.account-profile-text { min-width:0; display:grid; gap:3px; }
.account-profile-text strong { overflow-wrap:anywhere; font-size:15px; }
.permission-note { padding:12px 14px; border:1px solid color-mix(in srgb,var(--warn) 40%,var(--panel-edge)); border-radius:var(--radius-md); background:color-mix(in srgb,var(--warn) 7%,var(--surface)); }
.permission-note strong { color:var(--warn); font-size:13px; }
.permission-note p { margin:5px 0 0; line-height:1.55; }
@media (max-width:680px) {
  .material-dialog .mat-modal-grid { grid-template-columns:1fr; gap:16px; }
  .material-preview-panel { padding:16px; }
}
/* Instrument panels: readable data, distinct live states, neutral idle controls. */
.card-job { --job-tone:var(--accent); }
.card-job[data-state="ready"] { --job-tone:var(--ok); }
.card-job[data-state="paused"] { --job-tone:var(--warn); }
.card-job[data-state="offline"] { --job-tone:var(--muted); }
.card-job .job-body { gap:clamp(12px,1.3vw,30px); padding:4px 0; min-height:112px; }
.card-job .ring-wrap,.card-job .ring { width:clamp(100px,7vw,156px); height:auto; aspect-ratio:1; }
.card-job .ring { background:conic-gradient(var(--job-tone) calc(var(--p,0)*1%),var(--surface-2) 0); box-shadow:0 0 22px color-mix(in srgb,var(--job-tone) 13%,transparent); }
.card-job .ring::after { width:85%; height:85%; background:radial-gradient(circle,color-mix(in srgb,var(--job-tone) 6%,var(--surface)),var(--surface)); box-shadow:inset 0 0 0 1px var(--panel-edge); }
.card-job .ready .ring { background:color-mix(in srgb,var(--ok) 40%,var(--surface)); }
.card-job .offline .ring { box-shadow:none; }
.card-job .ready .ready-icon { width:36%; stroke-width:1.75; }
#job-preview { object-fit:contain; border-radius:0; width:68%; height:49%; top:13%; }
.card-job .job-state { font-size:clamp(24px,1.55vw,34px); }
.card-job .job-file { white-space:normal; overflow-wrap:anywhere; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
.job-stats { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; margin:0 0 12px; }
.job-stats[hidden] { display:none; }
.job-stat { min-width:0; padding:8px 10px; background:var(--surface-2); border:1px solid var(--panel-edge); border-radius:var(--radius-sm); display:grid; gap:4px; }
.job-stat span { font-size:11px; color:var(--muted); }
.job-stat strong { font-size:clamp(12px,.85vw,17px); font-weight:650; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
#job-controls button { border-radius:var(--radius-sm); }
#job-controls button:not(.danger):not(:disabled) { color:var(--accent-text); background:var(--accent-soft); border-color:color-mix(in srgb,var(--accent) 45%,var(--panel-edge)); }
.card-temps .control-tile { position:relative; background:var(--surface-2); justify-content:space-between; }
.card-temps .control-tile:has(#temp-nozzle) { --instrument:var(--nozzle); }
.card-temps .control-tile:has(#temp-bed) { --instrument:var(--bed); }
.card-temps .control-tile:has(#temp-nozzle),.card-temps .control-tile:has(#temp-bed) { background:linear-gradient(150deg,color-mix(in srgb,var(--instrument) 9%,transparent),transparent 74%),var(--surface-2); }
.card-temps .control-tile .metric-label { min-height:1.4em; }
.card-temps .control-tile .metric-val { font-variant-numeric:tabular-nums; }
.card-temps .control-tile .metric-label { font-size:clamp(12px,.76vw,16px); }
.card-temps .control-tile .metric-val:not(#light-state) { font-size:clamp(20px,1.35vw,32px); }
.card-temps .fan-meter { margin-top:auto; }
.card-temps .control-tile .temp-bar { margin-top:auto; }
.card-temps .control-tile .metric-label svg { color:var(--instrument,var(--muted)); }
.fan-meter { height:4px; background:var(--surface-elevated); border-radius:999px; overflow:hidden; }
.fan-meter span { display:block; height:100%; width:0; background:var(--accent-text); border-radius:inherit; transition:width var(--motion-fast); }
#card-materials:not(.external) .ace-tray { border:0; background:transparent; padding:0; gap:8px; align-items:stretch; }
#card-materials:not(.external) .spool-slot { border:1px solid var(--panel-edge); background:var(--surface-2); padding:12px 4px; justify-content:center; min-height:110px; gap:8px; }
#card-materials:not(.external) .spool-slot:hover:not(:disabled) { border-color:var(--accent); background:var(--surface-hover); }
#card-materials:not(.external) .spool-num { width:auto; min-width:24px; height:22px; border:1px solid var(--panel-edge); border-radius:6px; font-size:12px; }
#card-materials:not(.external) .spool-type { max-width:100%; overflow-wrap:anywhere; font-weight:650; }
#card-materials .slot-empty .spool-type { color:var(--muted); }
#card-materials.external .ace-tray { background:linear-gradient(135deg,var(--accent-soft),transparent 75%),var(--surface-2); }
#card-materials.external .spool-slot { border:1px solid transparent; }
#card-materials.external .spool-slot:hover:not(:disabled) { border-color:var(--accent); }
#card-axis .axis-stage { zoom:1; display:grid; grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); align-items:stretch; gap:10px; }
.axis-group { min-width:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; border:1px solid var(--panel-edge); background:var(--surface-2); border-radius:var(--radius-md); padding:10px 8px; }
.axis-group-label { color:var(--muted); font-size:13px; font-weight:650; letter-spacing:.09em; }
#card-axis .dpad { width:min(100%,clamp(150px,10vw,192px)); height:auto; aspect-ratio:1; background:transparent; border:0; box-shadow:none; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); grid-template-rows:repeat(3,minmax(0,1fr)); gap:5px; place-items:stretch; }
#card-axis .dpad-btn,#card-axis .dpad-home { position:static; transform:none; width:100%; height:100%; min-width:0; padding:0; border-radius:var(--radius-sm); font-size:14px; font-weight:650; color:var(--fg); background:var(--surface); border:1px solid var(--panel-edge); }
#card-axis .dpad-n { grid-area:1/2; }
#card-axis .dpad-w { grid-area:2/1; }
#card-axis .dpad-home { grid-area:2/2; background:var(--accent-soft); border-color:var(--accent); color:var(--accent-text); }
#card-axis .dpad-e { grid-area:2/3; }
#card-axis .dpad-s { grid-area:3/2; }
#card-axis .dpad-home svg,#card-axis .z-rail svg { width:19px; height:19px; }
#card-axis .z-rail { width:min(100%,clamp(96px,6.6vw,126px)); background:transparent; border:0; padding:0; gap:7px; }
#card-axis .z-rail button { width:100%; min-height:44px; height:auto; padding:6px; font-size:14px; border-radius:var(--radius-sm); border:1px solid var(--panel-edge); }
#card-axis .dpad-btn:hover:not(:disabled),#card-axis .z-rail button:hover:not(:disabled) { background:var(--surface-hover); border-color:var(--accent); }
#card-axis .dpad-btn:active:not(:disabled),#card-axis .z-rail button:active:not(:disabled) { background:var(--accent); color:var(--accent-fg); }
@media(max-width:420px) { #card-axis .axis-stage { gap:6px; } .axis-group { padding:8px 4px; } #card-axis .dpad-btn,#card-axis .z-rail button { font-size:12px; } }
#card-axis .axis-hint { padding:8px 10px; border-radius:var(--radius-sm); background:var(--accent-soft); }
#card-axis.motion-unavailable .axis-hint { background:var(--surface-2); }
#card-axis.motion-unavailable .axis-group { border-color:var(--border); }
.temperature-history .legend span { padding:4px 8px; background:var(--surface-2); border-radius:6px; font-variant-numeric:tabular-nums; }
@media (max-width:420px) {
  .card-job .ring-wrap,.card-job .ring { width:88px; }
  .job-stat { padding:7px 5px; }
  #card-materials:not(.external) .ace-tray { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
/* Equipment illustrations and material indicators share the existing theme. */
.card-info .device-preview { position:relative; isolation:isolate; padding:8px; background:radial-gradient(ellipse at 50% 65%,var(--accent-soft),transparent 72%); border-radius:var(--radius-lg); }
.card-info .device-preview svg { filter:drop-shadow(0 6px 5px #00000028); }
.card-info .device-kv { gap:8px 12px; }
.card-info .device-name { font-weight:650; }
.card-info .device-slide-nav { border:1px solid var(--panel-edge); }
.spool-drum:not(.empty) { border-block:0; border-radius:12% / 8%; background:linear-gradient(180deg,#0007 0%,#ffffff25 12%,transparent 35%,#0002 70%,#0009 100%),repeating-linear-gradient(90deg,#ffffff22 0 1px,#00000026 1px 2px,transparent 2px 3px),var(--spool-color,#28302A); box-shadow:inset 0 1px #ffffff30,0 6px 10px #00000028; }
.spool-drum:not(.empty)::before,.spool-drum:not(.empty)::after { inset:-3px auto -3px 0; width:17%; border-radius:40% / 9%; background:linear-gradient(180deg,#81909d,#d0dbe2 14%,#748391 42%,#455461 82%,#26323c); box-shadow:inset 1px 0 #ffffff60,1px 0 3px #00000040; }
.spool-drum:not(.empty)::after { left:auto; right:0; }
#card-materials:not(.external) .spool-slot { justify-content:flex-start; padding:10px 4px; gap:9px; }
#card-materials:not(.external) .spool-num { align-self:flex-start; margin-left:5px; background:var(--surface); color:var(--fg); font-weight:700; }
#card-materials:not(.external) .spool-drum { width:clamp(36px,3vw,64px); height:auto; aspect-ratio:3/4; margin-top:4px; }
#card-materials:not(.external) .spool-type { font-size:clamp(12px,.85vw,16px); }
#card-materials:not(.external) .slot-empty { background:var(--surface); border-style:dashed; }
#card-materials .slot-color { display:flex; flex-wrap:wrap; justify-content:center; align-items:center; gap:4px; min-height:16px; max-width:100%; color:var(--muted); font:10px/1.35 var(--font); font-variant-numeric:tabular-nums; }
#card-materials .slot-color > span:first-child { width:9px; height:9px; flex:none; border-radius:50%; border:1px solid var(--border-strong); }
#card-materials .slot-color > span:last-child { overflow-wrap:anywhere; }
#card-materials .drying-sep { border-top:1px solid var(--panel-edge); padding:10px 0 0; }
#card-materials .drying-row { font-size:13px; font-weight:550; }
#card-materials .dry-chip { font-size:12px; }
#card-materials .drying-active .dry-chip { background:color-mix(in srgb,var(--warn) 19%,transparent); border:1px solid color-mix(in srgb,var(--warn) 35%,transparent); }
#card-materials.external .spool-slot { gap:6px clamp(14px,1.8vw,40px); }
.camera-stage:has(video[hidden]) { background:radial-gradient(ellipse at 50% 45%,var(--accent-soft),transparent 66%),repeating-linear-gradient(0deg,color-mix(in srgb,var(--fg) 4%,transparent) 0 1px,transparent 1px 28px),repeating-linear-gradient(90deg,color-mix(in srgb,var(--fg) 4%,transparent) 0 1px,transparent 1px 28px),var(--surface-2); }
.camera-idle-icon { display:grid; place-items:center; flex:none; width:48px; height:48px; border:1px solid var(--panel-edge); border-radius:var(--radius-md); background:var(--surface-elevated); color:var(--accent-text); }
.camera-idle-icon svg { display:block; width:24px; height:24px; }
.camera-stage.connecting:has(video[hidden])::before { width:38px; height:38px; background:none; border:3px solid var(--border-strong); border-top-color:var(--accent); border-radius:50%; animation:camera-wait 1s linear infinite; }
@keyframes camera-wait { from { transform:translateY(-35%) rotate(0deg); } to { transform:translateY(-35%) rotate(360deg); } }
.camera-hint,.camera-connecting-hint { position:absolute; top:calc(50% + 24px); left:50%; transform:translateX(-50%); color:var(--muted); font-size:clamp(12px,.8vw,16px); text-align:center; width:90%; white-space:normal; }
.camera-connecting-hint { display:none; }
.camera-stage.connecting:has(video[hidden]) .camera-connecting-hint { display:block; }
#camera-button.cam-overlay { width:46px; height:46px; border:1px solid var(--panel-edge); }
#camera-button.cam-overlay.stop:hover:not(:disabled) { background:color-mix(in srgb,var(--danger) 12%,var(--surface-elevated)); border-color:var(--danger); }
.camera-fullscreen { width:46px; height:46px; border:1px solid var(--panel-edge); background:var(--surface-elevated); }
@media(prefers-reduced-motion:reduce) { .camera-stage.connecting:has(video[hidden])::before { animation:none; } }
/* A Full HD display has less usable height inside the Orca tab.
   Use the WebView viewport, not monitor resolution; retain natural layout
   and scrolling as a fallback for genuinely small windows. */
@media (min-width:1181px) and (max-height:1100px) {
  .layout { grid-template-columns:clamp(210px,14vw,270px) minmax(0,1fr); }
  .main { padding:12px 16px; gap:10px; }
  .dashboard-tools { padding:0 0 8px; gap:8px; flex:none; }
  .dashboard-tools > button { min-height:32px; padding-block:5px; }
  .grid { grid-template-rows:auto auto; gap:10px; flex:1 0 auto; }
  .grid > .card { padding:12px 14px; }
  .grid .card-head { margin-bottom:8px; flex:none; }
  .grid .card-title { font-size:clamp(15px,.9vw,18px); }
  .grid .job-body { gap:14px; margin-bottom:8px; min-height:96px; padding:0; }
  .card-job .ring-wrap,.card-job .ring { width:clamp(94px,12vh,116px); }
  .card-job .job-state { font-size:clamp(22px,1.45vw,28px); }
  .job-meta { gap:3px; }
  .job-stats { gap:5px; margin-bottom:8px; }
  .job-stat { padding:5px 8px; gap:2px; }
  .controls button { min-height:32px; padding-block:5px; }
  .card-temps .control-grid { gap:7px; grid-template-rows:repeat(2,minmax(0,1fr)); }
  .card-temps .control-tile { padding:7px 9px; gap:4px; }
  .card-temps .control-tile .metric-label { min-height:0; font-size:12px; }
  .card-temps .control-tile .metric-val:not(#light-state) { font-size:clamp(19px,1.3vw,25px); }
  .control-tile .metric-label + div { min-height:0; }
  .card .switch,.control-tile .metric-label svg { zoom:1; }
  #speed-mode-group { padding:2px; gap:2px; }
  #speed-mode-group button { padding:4px 8px; }
  .card-info .device-card-body { zoom:1; }
  #card-camera .camera-stage:not(:fullscreen) {
    width:min(100%,calc(clamp(132px,22vh,225px) * 16 / 9));
    aspect-ratio:16 / 9;
  }
  #card-camera .camera-stage button { zoom:1; }
  #camera-button.cam-overlay,.camera-fullscreen { width:36px; height:36px; bottom:9px; }
  #camera-button.cam-overlay { left:9px; }
  .camera-fullscreen { right:9px; }
  .native-camera-row { padding-top:6px; gap:5px; }
  .native-camera-row button { padding:5px 9px; }
  .seg-tab { padding:4px 10px; }
  #card-materials:not(.external) .ace-tray { gap:6px; margin-bottom:6px; }
  #card-materials:not(.external) .spool-slot { min-height:0; padding:6px 3px; gap:5px; justify-content:center; }
  #card-materials:not(.external) .spool-num { min-width:20px; height:18px; font-size:11px; }
  #card-materials:not(.external) .spool-drum { width:clamp(35px,5vh,48px); zoom:1; margin-top:1px; }
  #card-materials .drying-sep { padding-top:6px; gap:5px; }
  .dry-summary { padding:5px 8px; font-size:11px; gap:6px; }
  #card-axis .step-switch { margin-bottom:6px; }
  #card-axis .step-btn { padding:4px 7px; }
  .axis-group { padding:5px; gap:5px; }
  #card-axis .dpad { width:min(100%,clamp(126px,16vh,165px)); gap:4px; }
  #card-axis .z-rail { gap:5px; }
  #card-axis .z-rail button { min-height:34px; padding:4px; }
  #card-axis .axis-hint { margin-top:6px; padding:5px 7px; font-size:12px; }
  .temperature-history { flex:0 0 auto; padding:10px 14px; gap:3px; }
  .temperature-history .card-head { margin:0; }
  .temperature-history .legend span { padding:3px 6px; }
  #plot { flex:none; height:clamp(66px,10vh,110px); min-height:0; margin:2px 0; }
  .chart-range { font-size:12px; }
}
/* At 125% desktop scaling a Full HD WebView can be only 780px high.
   Recover space without clipping controls or hiding the temperature graph. */
@media (min-width:1181px) and (max-height:800px) {
  .main { padding-block:8px; gap:8px; }
  .grid { gap:8px; }
  .grid > .card { padding-block:8px; }
  .grid .card-head { margin-bottom:6px; }
  .grid .job-body { margin-bottom:6px; }
  .job-stats { margin-bottom:6px; }
  #card-camera .camera-stage:not(:fullscreen) {
    width:min(100%,calc(clamp(120px,20vh,170px) * 16 / 9));
  }
  #card-axis .dpad { width:min(100%,clamp(114px,15vh,150px)); }
  #card-axis .axis-group { padding-block:4px; gap:4px; }
  #card-materials:not(.external) .spool-slot { padding-block:4px; gap:4px; }
  .temperature-history { padding-block:8px; }
  #plot { height:clamp(64px,9vh,76px); }
}
/* AnySharik Mission Control: the print and live view share a workspace,
   with compact device instruments and a separate service/analytics row. */
.main { --cockpit-edge:color-mix(in srgb,var(--accent) 23%,var(--panel-edge)); }
.monitor-group,.machine-group,.analytics-row { min-width:0; display:grid; gap:10px; }
.monitor-group { grid-template-columns:minmax(0,1fr) minmax(0,1.18fr); border:1px solid var(--cockpit-edge); border-radius:var(--radius-lg); background:linear-gradient(125deg,var(--accent-soft),transparent 58%),var(--surface); box-shadow:var(--shadow-card); gap:0; }
.monitor-group > .card { border:0; box-shadow:none; background:transparent; min-width:0; padding:14px; }
.monitor-group > .card-job { border-right:1px solid var(--panel-edge); border-radius:var(--radius-lg) 0 0 var(--radius-lg); }
.machine-group { grid-template-rows:auto 1fr; }
.analytics-row { grid-template-columns:minmax(0,2fr) minmax(0,1fr); align-items:stretch; }
.analytics-row > .card { min-width:0; }
.quick-actions .card-head { margin:0 0 8px; }
.quick-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:6px; flex:1; }
.quick-grid button { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:6px; min-width:0; min-height:44px; padding:6px 3px; font-size:11px; line-height:1.25; color:var(--muted); overflow-wrap:anywhere; }
.quick-grid button svg { flex:none; color:var(--accent-text); }
.quick-grid button:hover { color:var(--fg); }
#card-camera .camera-stage:not(:fullscreen) { width:100%; min-height:140px; height:auto; flex:1 0 auto; aspect-ratio:16/9; margin:0; }
#card-camera .card-head { gap:6px; }
#card-camera .camera-stage.connecting:has(video[hidden])::before { width:36px; height:36px; transform:translateY(-35%); }
.camera-start-panel { position:absolute; inset:0; display:none; align-items:center; justify-content:center; flex-direction:column; padding:8px; gap:6px; color:var(--muted); font-size:11px; text-align:center; }
.camera-stage:has(video[hidden]):not(.connecting) .camera-start-panel { display:flex; }
body .camera-start-button { display:inline-flex; align-items:center; gap:6px; background:var(--accent-soft); border-color:color-mix(in srgb,var(--accent) 50%,var(--panel-edge)); color:var(--accent-text); padding:7px 12px; font-size:13px; border-radius:8px; }
.camera-stage:has(video[hidden]):not(.connecting) #camera-button { visibility:hidden; }
body .camera-start-button:hover:not(:disabled) { background:color-mix(in srgb,var(--accent) 18%,var(--surface-2)); border-color:var(--accent); }
.camera-stage #camera-video { object-fit:contain; }
.card-info .device-card-body { gap:8px; }
.card-info .device-preview { width:58px; height:66px; padding:4px; }
.card-info .device-title-row { flex-direction:row; align-items:center; flex-wrap:wrap; gap:4px 8px; }
.card-info .device-details { gap:3px; }
.card-info .device-kv { gap:2px 8px; font-size:11px; }
.card-info .device-dots { margin-top:4px; }
.machine-group .card-info .card-head { margin-bottom:4px; }
.machine-group .card-temps .card-head { margin-bottom:6px; }
@media (min-width:1181px) {
  .grid { grid-template-columns:repeat(12,minmax(0,1fr)); grid-template-rows:auto auto; align-items:stretch; }
  .monitor-group { grid-column:span 8; }
  .machine-group { grid-column:span 4; }
  #card-materials,#card-axis { grid-column:span 6; }
  .monitor-group .job-body { flex:1; align-items:center; }
  .monitor-group .card-job .job-stats { margin-top:auto; }
  .monitor-group .card-job .ring-wrap,.monitor-group .card-job .ring { width:clamp(86px,7vw,125px); }
  .monitor-group .card-job .job-state { font-size:clamp(21px,1.55vw,30px); }
  .monitor-group .card-job .job-body { gap:12px; }
  .machine-group > .card { padding:10px 12px; }
  .machine-group .card-temps .control-tile { padding:5px 8px; gap:3px; }
  .machine-group .card-temps .control-tile .metric-val:not(#light-state) { font-size:clamp(18px,1.2vw,24px); }
  .machine-group .card-temps .control-tile .metric-label { font-size:12px; min-height:0; }
  .machine-group .card-temps .control-tile .metric-label + div { min-height:0; }
  .machine-group .card-temps .control-grid { gap:5px; }
  .machine-group .card-temps > div:last-child { margin-top:6px !important; padding-top:5px !important; }
  .machine-group .card-temps #speed-mode-group button { padding:3px 7px; }
  #card-materials:not(.external) { display:grid; grid-template-columns:minmax(0,1fr) minmax(112px,.32fr); grid-template-rows:auto auto 1fr; column-gap:10px; }
  #card-materials:not(.external) .card-head { grid-column:1/-1; }
  #card-materials:not(.external) .seg-tabs { grid-column:1; }
  #card-materials:not(.external) .ace-tray { grid-column:1; margin:0; }
  #card-materials:not(.external) .drying-sep { grid-column:2; grid-row:2/4; align-content:center; border-top:0; border-left:1px solid var(--panel-edge); padding:0 0 0 10px; }
  #card-materials:not(.external) .dry-summary { flex-wrap:wrap; gap:5px; }
  #card-materials:not(.external) .dry-summary > span:last-child { display:none; }
  #card-materials:not(.external) .spool-slot { justify-content:center; min-height:0; }
  #card-axis .axis-stage { grid-template-columns:minmax(0,1.3fr) minmax(0,1fr); }
  #card-axis .axis-group { flex-direction:row; gap:12px; }
  #card-axis .dpad { width:min(100%,clamp(104px,13vh,150px)); }
  #card-axis .axis-hint { margin-top:5px; }
  #card-axis .z-rail button { min-height:30px; }
  .analytics-row .temperature-history { flex:1; }
  .quick-actions { padding:10px 12px; }
}
@media(min-width:1181px) and (max-height:1100px) {
  .monitor-group > .card { padding:10px 12px; }
  .monitor-group .card-head { margin-bottom:7px; }
  .monitor-group .job-body { min-height:84px; }
  .monitor-group .card-job .job-stats { gap:4px; }
  .monitor-group .card-job .job-stat { padding:5px; }
  .monitor-group .card-job .controls { gap:4px; }
  #card-camera .camera-stage:not(:fullscreen) { min-height:140px; aspect-ratio:auto; flex:1; }
  #card-camera .native-camera-row { padding-top:6px; }
  .machine-group .card-info .device-preview { height:54px; width:48px; }
  .machine-group .card-info .card-head { margin:0 0 3px; }
  .machine-group .card-info .more-btn { height:22px; }
  .machine-group .card-info .device-dots { margin-top:2px; }
  .machine-group .card-temps .control-tile { min-height:52px; }
  #card-materials:not(.external) .spool-slot { padding:6px 3px; gap:4px; }
  #card-materials:not(.external) .spool-drum { width:clamp(32px,4.7vh,46px); }
  .analytics-row #plot { height:clamp(64px,9vh,95px); }
  .analytics-row .quick-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .quick-grid button { flex-direction:row; font-size:12px; min-height:32px; }
}
@media(min-width:1181px) and (max-height:800px) {
  .monitor-group,.machine-group,.analytics-row { gap:7px; }
  .monitor-group { gap:0; }
  .monitor-group > .card,.machine-group > .card { padding:7px 10px; }
  .machine-group .card-info .device-kv { gap:1px 6px; }
  .machine-group .card-temps .control-tile { min-height:48px; padding:4px 6px; }
  .machine-group .card-temps .control-tile .metric-val:not(#light-state) { font-size:19px; }
  #card-axis .dpad { width:min(100%,112px); }
  #card-axis .z-rail { gap:4px; }
  #card-axis .z-rail button { min-height:29px; }
  #card-materials:not(.external) .spool-drum { width:34px; }
  .analytics-row #plot { height:64px; }
  .quick-actions { padding:8px 10px; }
}
@media(max-width:1180px) {
  .monitor-group,.machine-group { grid-column:1/-1; }
  .machine-group { grid-template-columns:repeat(2,minmax(0,1fr)); grid-template-rows:auto; }
  .analytics-row { grid-template-columns:1fr; }
}
@media(max-width:700px) {
  .monitor-group,.machine-group { grid-template-columns:1fr; }
  .monitor-group > .card-job { border-right:0; border-bottom:1px solid var(--panel-edge); }
  .quick-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
/* Keep a distinct, restrained console look within either Orca theme. */
.monitor-group .card-job .ring { box-shadow:0 0 24px color-mix(in srgb,var(--job-tone) 15%,transparent); }
.machine-group .card-info,.analytics-row .quick-actions { background:linear-gradient(140deg,var(--accent-soft),transparent 65%),var(--surface); }
/* Compact Mission Control keeps the whole workspace visible inside Full HD
   WebViews. Use natural rows and retain scrolling below the supported range. */
@media(min-width:1181px) and (max-height:900px) {
  .main { padding-block:8px; gap:7px; }
  .dashboard-tools { padding-bottom:5px; }
  .grid,.machine-group,.analytics-row { gap:7px; }
  .grid > .card,.monitor-group > .card,.machine-group > .card { padding-block:8px; }
  .grid .card-head,.monitor-group .card-head { margin-bottom:5px; }
  .machine-group .card-info .card-head { margin-bottom:2px; }
  .machine-group .card-info .device-details { gap:2px; }
  .machine-group .card-info .device-kv { gap:1px 6px; line-height:1.25; }
  .machine-group .card-info .device-title-row .badge { padding-block:0; }
  .machine-group .card-info .device-dots { margin-top:1px; }
  .machine-group .card-temps .control-tile { min-height:46px; gap:2px; padding:4px 6px; }
  .machine-group .card-temps .control-tile .metric-val:not(#light-state) { font-size:20px; line-height:1.2; }
  .machine-group .card-temps .control-tile .metric-label { line-height:1.2; }
  .machine-group .card-temps > div:last-child { margin-top:4px !important; padding-top:4px !important; }
  #card-axis .dpad { width:min(100%,108px); }
  #card-axis .axis-group { padding:4px; gap:6px; }
  #card-axis .z-rail { gap:4px; }
  #card-axis .z-rail button { min-height:28px; padding:3px; }
  #card-axis .step-switch { margin-bottom:4px; }
  #card-axis .axis-hint { margin-top:4px; padding-block:4px; }
  #card-materials:not(.external) .spool-slot { padding-block:4px; gap:4px; }
  #card-materials:not(.external) .spool-drum { width:34px; }
  .analytics-row .card { padding-block:8px; }
  .analytics-row .quick-actions .card-head { margin-bottom:5px; }
  .analytics-row .quick-grid { gap:4px; }
  .analytics-row .quick-grid button { min-height:28px; padding-block:3px; }
  .analytics-row #plot { height:64px; }
}
@media(min-width:1181px) and (max-height:800px) {
  .main { padding-block:6px; gap:6px; }
  .grid,.machine-group,.analytics-row { gap:6px; }
  .grid > .card,.monitor-group > .card,.machine-group > .card { padding-block:6px; }
  .machine-group .card-temps .control-tile { min-height:42px; }
  #card-axis .dpad { width:min(100%,102px); }
  .analytics-row .card { padding-block:6px; }
  .analytics-row #plot { height:60px; }
}
/* Mission Control polish: a calmer instrument palette and useful idle state. */

.ready-actions { display:grid; grid-template-columns:1fr; gap:5px; flex:none; }
.ready-actions[hidden] { display:none; }
.ready-actions button { min-height:32px; display:flex; align-items:center; justify-content:center; gap:7px; padding:5px 8px; font-size:12px; }
.ready-actions .ready-primary { background:var(--accent-soft); border-color:color-mix(in srgb,var(--accent) 45%,var(--panel-edge)); color:var(--accent-text); font-weight:650; }
.card-job[data-state="ready"] .job-body { margin-bottom:8px; }
.camera-format { position:absolute; top:10px; left:10px; z-index:2; padding:4px 8px; border-radius:6px; background:var(--surface-elevated); border:1px solid var(--panel-edge); color:var(--fg); font-size:11px; font-variant-numeric:tabular-nums; pointer-events:none; }
.camera-format[hidden] { display:none; }
#card-camera .camera-stage { box-shadow:var(--shadow-card); }
.camera-start-panel { gap:8px; }
body .camera-start-button { padding:9px 15px; }
#card-axis .axis-group { background:color-mix(in srgb,var(--surface-2) 85%,var(--surface)); }
#card-axis .dpad-home { border-color:color-mix(in srgb,var(--accent) 70%,var(--panel-edge)); }
#card-axis .dpad-btn,#card-axis .z-rail button { font-size:14px; }
@supports (width:1cqh) {
  @media(min-width:1181px) and (max-height:1100px) {
    #card-axis .axis-group { container-type:size; min-height:124px; }
    #card-axis .dpad { width:min(72%,clamp(104px,calc(100cqh - 8px),176px)); }
    #card-axis .z-rail { width:min(65%,144px); }
    #card-axis .z-rail button { min-height:clamp(28px,calc((100cqh - 12px)/3),46px); }
  }
  @media(min-width:1181px) and (max-height:900px) {
    #card-axis .axis-group { min-height:116px; }
  }
  @media(min-width:1181px) and (max-height:800px) {
    #card-axis .axis-group { min-height:110px; }
  }
}
/* Independent AnySharik visual language. These styles use only our own tokens;
   no remote fonts, images, or native theme colors are required. */
html body { background:radial-gradient(ellipse at 42% -20%,var(--accent-soft),transparent 58%),var(--canvas); }
.sidebar { background:linear-gradient(180deg,var(--surface),var(--canvas)); }
.brand-wordmark { display:grid; gap:0; min-width:0; }
.brand-left { min-width:0; }
.brand-left .brand-mark { flex:none; }
.sidebar .brand { flex-direction:column; align-items:stretch; gap:7px; }
.brand-version-line { display:flex; align-items:center; flex-wrap:wrap; gap:3px 6px; }
.plugin-version { display:inline-flex; color:var(--muted); font-size:11px; font-weight:600; font-variant-numeric:tabular-nums; white-space:nowrap; }
.plugin-update { border:1px solid color-mix(in srgb,var(--accent) 45%,var(--panel-edge)); border-radius:var(--radius-sm); padding:6px 8px; color:var(--accent-text); background:var(--accent-soft); font-size:11px; line-height:1.4; min-width:0; }
.plugin-update[hidden] { display:none; }
.plugin-update summary { display:flex; align-items:center; flex-wrap:wrap; gap:4px 6px; cursor:pointer; font-weight:650; list-style:none; }
.plugin-update summary::-webkit-details-marker { display:none; }
.plugin-update summary:focus-visible { outline:2px solid var(--accent); outline-offset:2px; border-radius:3px; }
.plugin-update summary svg { flex:none; }
.plugin-update p { margin:6px 0 0; color:var(--fg); font-size:11px; }
.plugin-update-version { white-space:nowrap; }
.auth-plugin-version { display:flex; justify-content:center; gap:6px; margin-bottom:12px; font-weight:650; }
#auth-gate .plugin-update { margin:0 0 14px; text-align:left; }
.brand-wordmark .brand-name { font-size:19px; line-height:1.15; letter-spacing:-.04em; }
.brand-wordmark .brand-sub { font-size:9px; font-weight:650; letter-spacing:.13em; color:var(--muted); line-height:1.5; }
.sidebar .brand-mark { background:linear-gradient(145deg,#2cddd4,#168a9d); color:#062526; border:1px solid #65eee688; box-shadow:0 0 16px #27c9c42b; }
.printer-item { background:color-mix(in srgb,var(--surface) 75%,var(--canvas)); border-radius:var(--radius-md); }
.printer-item.selected:not(.is-offline) { border-color:var(--accent); background:linear-gradient(110deg,var(--accent-soft),transparent),var(--surface); box-shadow:inset 3px 0 var(--accent),0 0 16px var(--accent-soft); }
.printer-item.selected:not(.is-offline) .printer-icon { color:var(--accent-text); background:var(--accent-soft); }
.dashboard-tools { border-color:var(--panel-edge); }
.dashboard-tools > button { background:var(--surface); border-color:var(--panel-edge); }
.dashboard-tools > button:hover:not(:disabled) { background:var(--surface-hover); border-color:var(--accent); }
.card { background:linear-gradient(145deg,color-mix(in srgb,var(--surface) 85%,var(--surface-elevated)),var(--surface) 55%); border-color:var(--panel-edge); }
.monitor-group { background:radial-gradient(ellipse at 0% 0%,var(--accent-soft),transparent 68%),var(--surface); }
.monitor-group > .card { background:transparent; }
.card-title { font-weight:700; letter-spacing:-.018em; }
.card-title::before { content:""; display:inline-block; width:3px; height:.85em; margin-right:8px; border-radius:3px; vertical-align:-.02em; background:var(--accent); opacity:.85; }
#printer-title::before { display:none; }
.card-temps .control-tile,.job-stat,#card-materials:not(.external) .spool-slot { border-color:var(--panel-edge); box-shadow:inset 0 1px #ffffff08; }
.card-temps .control-tile:has(#temp-nozzle),.card-temps .control-tile:has(#temp-bed) { background:linear-gradient(130deg,color-mix(in srgb,var(--instrument) 13%,var(--surface-2)),var(--surface-2) 85%); }
.card-temps .control-tile:has(#light-switch.on) { border-color:color-mix(in srgb,var(--accent) 45%,var(--panel-edge)); background:linear-gradient(130deg,var(--accent-soft),transparent),var(--surface-2); }
.temp-bar,.fan-meter { background:color-mix(in srgb,var(--fg) 10%,var(--surface)); }
.fan-meter span { background:var(--accent); }
#card-axis .axis-group { background:color-mix(in srgb,var(--surface) 72%,var(--surface-2)); }
#card-axis .dpad-btn,#card-axis .z-rail button { background:var(--surface-elevated); border:1px solid var(--panel-edge); }
#card-axis .dpad-btn:hover:not(:disabled),#card-axis .z-rail button:hover:not(:disabled) { border-color:var(--accent); background:var(--surface-hover); }
.quick-grid button { background:linear-gradient(150deg,var(--surface-2),var(--surface)); border-color:var(--panel-edge); }
.quick-grid button:hover:not(:disabled) { border-color:var(--accent); background:var(--surface-hover); }
.ready-actions .ready-primary { box-shadow:0 0 14px var(--accent-soft); }
.appearance-settings { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; }
.appearance-settings select { max-width:100%; min-width:0; border:1px solid var(--panel-edge); border-radius:var(--radius-sm); background:var(--surface-2); color:var(--fg); padding:6px 8px; }
:root[data-anysharik-theme="dark"] .card-temps .control-tile .metric-val { text-shadow:0 1px 5px #00000030; }
@media(prefers-reduced-motion:reduce) { .printer-item,.card,.brand-mark { transition:none; } }
.sidebar-foot .panel-settings-button {
  display:flex; align-items:center; gap:9px; justify-content:flex-start;
  width:100%; min-height:32px; padding:7px 10px;
  color:var(--muted); background:transparent; border-color:transparent;
  font-size:13px;
}
.sidebar-foot .panel-settings-button:hover { color:var(--fg); background:var(--surface-2); border-color:var(--panel-edge); }
.sidebar-foot .panel-settings-button svg { color:var(--accent-text); flex:none; }
/* Display preferences affect presentation only. */
#panel-settings-modal .modal { max-width:620px; }
.settings-section { border:1px solid var(--panel-edge); border-radius:var(--radius-md); padding:10px 12px; margin-bottom:10px; background:var(--surface-2); }
.settings-section h3 { margin:0 0 6px; font-size:14px; color:var(--accent-text); }
.settings-section .appearance-settings { padding:5px 0; gap:6px; min-height:32px; }
.settings-section .appearance-settings label { flex:1 1 155px; color:var(--fg); font-size:13px; }
.settings-section select { flex:0 1 235px; }
.settings-section p { margin:6px 0 0; font-size:12px; }
.theme-swatches { display:grid; grid-template-columns:repeat(6,1fr); gap:5px; margin:4px 0 6px; }
.theme-swatches i { height:19px; border:1px solid var(--panel-edge); border-radius:5px; }
.sidebar .brand-mark { background:linear-gradient(145deg,var(--accent),var(--accent-text)); color:var(--accent-fg); border-color:var(--panel-edge); box-shadow:0 0 16px var(--accent-soft); }
:root[data-anysharik-motion="reduced"] *, :root[data-anysharik-motion="reduced"] *::before, :root[data-anysharik-motion="reduced"] *::after { animation:none !important; transition:none !important; }
:root[data-anysharik-camera-fit="cover"] #card-camera .camera-stage:not(:fullscreen) #camera-video { object-fit:cover; }
:root[data-anysharik-camera-info="hide"] #camera-format { display:none !important; }
@media(min-width:1181px) {
  :root[data-anysharik-density="compact"] .main { padding-block:6px; gap:6px; }
  :root[data-anysharik-density="compact"] .grid,
  :root[data-anysharik-density="compact"] .machine-group,
  :root[data-anysharik-density="compact"] .analytics-row { gap:6px; }
  :root[data-anysharik-density="compact"] .grid > .card,
  :root[data-anysharik-density="compact"] .monitor-group > .card,
  :root[data-anysharik-density="compact"] .machine-group > .card,
  :root[data-anysharik-density="compact"] .analytics-row > .card { padding-block:6px; }
  :root[data-anysharik-density="compact"] .card-head { margin-bottom:5px; }
}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <defs>
    <linearGradient id="case" x2=".7" y2="1">
      <stop stop-color="#e5ebee"/><stop offset="1" stop-color="#84919e"/>
    </linearGradient>
    <linearGradient id="glass" x2=".3" y2="1">
      <stop stop-color="#465669"/><stop offset="1" stop-color="#10161e"/>
    </linearGradient>
    <symbol id="printer-art" viewBox="0 0 96 108">
      <ellipse cx="48" cy="99" rx="44" ry="6" fill="#0003"/>
      <path fill="#141c24" d="M12 90h11v10H12zm52 0h11v10H64z"/>
      <path fill="#667380" d="M9 13 24 5h61l6 6v75l-12 9H9z"/>
      <path fill="#c5ced6" d="M9 13 24 5h61l-9 8z"/>
      <path fill="#303c48" d="m24 11 7-4h44l-5 4z"/>
      <rect x="6" y="12" width="74" height="84" rx="6" fill="url(#case)"/>
      <rect x="11" y="23" width="64" height="63" rx="4" fill="url(#glass)" stroke="#1c2632" stroke-width="2"/>
      <path stroke="#84929d" stroke-width="2" d="M18 29v48m50-48v48M16 38h54"/>
      <path stroke="#cbffff" stroke-width="2" d="M19 27h47"/>
      <path fill="#131920" d="M16 40h54v4H16zM15 74h56v5H15z"/>
      <path fill="#99abb9" d="m15 74 8-7h40l8 7z"/>
      <rect x="32" y="33" width="22" height="20" rx="3" fill="url(#case)"/>
      <circle cx="43" cy="43" r="7" fill="#172431"/><circle cx="43" cy="43" r="3" fill="#566b78"/>
      <path fill="#ffaf55" d="M39 53h8l-3 5h-2z"/>
      <path fill="#ffffff14" d="M13 25h35L13 73z"/>
      <rect x="55" y="10" width="20" height="13" rx="2" fill="#101c2b"/>
      <path stroke="#69e1d1" stroke-width="2" d="M59 14h12m-12 4h7"/>
      <path stroke="#455361" stroke-width="2" d="M15 90h16m53-43v24m3-26v24"/>
    </symbol>
    <symbol id="open-frame" viewBox="0 0 96 108">
      <ellipse cx="47" cy="99" rx="46" ry="6" fill="#0004"/>
      <path fill="#1a2230" d="M9 90h13v10H9zm55 0h13v10H64z"/>
      <path fill="url(#case)" d="M6 81h74v15H6zm5-2V9h66v70h-8V17H19v62z"/>
      <path fill="#374659" d="M80 81l9-8v16l-9 7zM18 17h3v60h-3zm59-8 4 4v63h-4z"/>
      <path stroke="#212e3e" stroke-width="7" d="M8 42h72"/>
      <path stroke="#a6b3c0" stroke-width="2" d="M8 41h72"/>
      <rect x="30" y="31" width="23" height="22" rx="4" fill="url(#case)"/>
      <circle cx="41" cy="42" r="8" fill="#222e39"/><circle cx="41" cy="42" r="4" fill="#667787"/>
      <path fill="#ffab69" d="M38 53h7l-3 6z"/>
      <path fill="#202c38" d="M7 73h67v6H7z"/>
      <path fill="#b29a76" d="m7 73 13-10h63l-9 10z"/>
      <rect x="71" y="68" width="22" height="17" rx="2" fill="#101c2b" stroke="#8b99a9"/>
      <path stroke="#69e1d1" stroke-width="2" d="M75 73h14m-14 5h8"/>
    </symbol>
    <symbol id="kobra-2" viewBox="0 0 96 108">
      <use href="#open-frame"/><path stroke="#3085d6" stroke-width="4" d="M12 11h64M31 52h21"/>
    </symbol>
    <symbol id="kobra-3" viewBox="0 0 96 108">
      <use href="#open-frame"/><path stroke="#f09b46" stroke-width="4" d="M30 33h23M10 84h20"/>
      <path fill="none" stroke="#bac4cd" stroke-width="2" d="M42 31Q36 -13 80 14"/>
    </symbol>
    <symbol id="photon" viewBox="0 0 96 108">
      <rect x="15" y="7" width="66" height="80" rx="6" fill="url(#glass)"/>
      <path stroke="#81909e" stroke-width="7" d="M48 16v52M28 39h40"/>
      <rect x="14" y="6" width="68" height="73" rx="5" fill="#efb93888" stroke="#ffd680"/>
      <rect x="13" y="77" width="70" height="22" rx="3" fill="url(#case)"/>
      <rect x="35" y="81" width="26" height="14" rx="2" fill="#16394a"/>
      <path stroke="#69e1d1" stroke-width="2" d="M39 85h18m-18 5h10"/>
    </symbol>
    <symbol id="fan-art" viewBox="0 0 24 24" fill="currentColor">
      <path id="blade" d="M10 9C3 1 15 0 16 4c1 3-2 5-3 5z"/>
      <use href="#blade" transform="rotate(90 12 12)"/><use href="#blade" transform="rotate(180 12 12)"/>
      <use href="#blade" transform="rotate(270 12 12)"/><circle cx="12" cy="12" r="2"/>
    </symbol>
  </defs>
</svg>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-left">
        <span class="brand-mark" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10"/></svg></span>
        <div class="brand-wordmark"><div class="brand-version-line"><span class="brand-name">AnySharik</span><span class="plugin-version">v__ANYSHARIK_VERSION__</span></div><span class="brand-sub">MISSION CONTROL</span></div>
      </div>
      <details class="plugin-update" hidden><summary><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V3m-5 5 5-5 5 5M4 16v4h16v-4"/></svg><span>Update available</span><span class="plugin-update-version"></span></summary><p>Update AnySharik through File → Plugins in OrcaSlicer.</p></details>
    </div>
    <div class="wb-tabs">
      <span class="wb-tab">Cloud Printers</span>
      <button class="icon-btn" onclick="refreshPrinters()" title="Refresh printers">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/></svg>
      </button>
    </div>

    <div id="printer-list" class="printer-list">
      <div class="empty-box">Connect your account to load printers.</div>
    </div>

    <div class="sidebar-foot">
      <button id="panel-settings-button" type="button" class="panel-settings-button" onclick="openPanelSettings()" aria-haspopup="dialog">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3" fill="var(--surface)"/><circle cx="15" cy="17" r="3" fill="var(--surface)"/></svg>
        <span>Panel settings</span>
      </button>
      <button class="account-btn" onclick="openAccountModal()">
        <span class="pill"><span class="dot offline" id="auth-dot"></span><span class="account-email" id="auth-label">Not connected</span></span>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
          <circle cx="12" cy="12" r="10"/><circle cx="12" cy="9" r="3"/><path d="M5 19a7.5 7.5 0 0 1 14 0"/>
        </svg>
      </button>
    </div>
  </aside>

  <main class="main">
    <div id="banner" class="banner"><span id="banner-text"></span><button class="banner-close" onclick="showBanner('')" title="Dismiss">&times;</button></div>

    <div class="dashboard-tools">
      <div><b id="connection" role="status">Telemetry idle</b><span id="connection-note"></span>
        <span class="diagnostics" hidden><button type="button" aria-label="MQTT" aria-describedby="mqtt-detail">i</button><span id="mqtt-detail" role="tooltip"></span></span></div>
      <button id="files-button" class="btn-inline" onclick="openHistoryModal('files')" disabled><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M7 18h11a4 4 0 0 0 0-8h-1a6 6 0 0 0-11.6 1A3.5 3.5 0 0 0 7 18Z"/></svg>Cloud files</button>
      <button id="history-button" class="btn-inline" onclick="openHistoryModal()" disabled><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M3 11a9 9 0 1 1 2.7 6.4M3 4v7h7M12 7v5l3 2"/></svg>Print history</button>
      <button id="language" onclick="switchLanguage()">RU</button>
    </div>
    <div class="grid">
      <div class="monitor-group">
      <section class="card card-job">
        <div class="card-head">
          <span class="card-title" id="printer-title">No printer selected</span>
          <span class="pill" id="mqtt-pill"><span class="dot" id="mqtt-dot"></span><span id="mqtt-label">Telemetry idle</span></span>
        </div>
        <div class="job-body">
          <div class="ring-wrap">
            <div class="ring" id="progress-ring" role="progressbar" aria-label="Print progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"></div>
            <img id="job-preview" hidden alt="" onerror="this.hidden=true">
            <span class="ring-text" id="progress-text">0%</span>
            <svg class="ready-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5L20 7"/></svg>
          </div>
          <div class="job-meta">
            <span class="badge" id="job-badge"><span class="dot" id="job-badge-dot"></span><span id="job-badge-text">Idle</span></span>
            <div class="job-state" id="job-state">Idle</div>
            <div class="job-file" id="job-file">No active print</div>
            <div class="metric-sub" id="last-update">Waiting for status</div>
          </div>
        </div>
        <div id="ready-actions" class="ready-actions" hidden>
          <button type="button" class="ready-primary" onclick="openHistoryModal('files')">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M3 6h7l2 3h9v12H3z"/><path d="m10 12 5 3-5 3z"/></svg>
            <span>Choose a cloud file</span>
          </button>
          <button type="button" onclick="openHistoryModal()"><span>Open print history</span></button>
        </div>
        <div id="job-details" class="job-stats" hidden>
          <div class="job-stat"><span>Layers</span><strong id="job-layers">—</strong></div>
          <div class="job-stat"><span>Remaining</span><strong id="job-remaining">—</strong></div>
          <div class="job-stat"><span>ETA</span><strong id="job-eta">—</strong></div>
        </div>
        <div class="controls" id="job-controls" style="display:none">
          <button id="btn-pause" class="btn-inline" onclick="sendControl('pause')" disabled>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>
            Pause
          </button>
          <button id="btn-resume" class="btn-inline" onclick="sendControl('resume')" disabled>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><polygon points="6,4 20,12 6,20"/></svg>
            Resume
          </button>
          <button id="btn-cancel" class="danger btn-inline" onclick="handleCancel()" disabled>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><rect x="5" y="5" width="14" height="14" rx="2"/></svg>
            Cancel print
          </button>
        </div>
      </section>
      <section class="card" id="card-camera">
        <div class="card-head"><span class="card-title">Camera</span><span id="camera-state">Camera stopped</span></div>
        <div class="camera-stage">
          <video id="camera-video" playsinline autoplay muted hidden></video>
          <span id="camera-format" class="camera-format" hidden></span>
          <div class="camera-start-panel">
            <span class="camera-idle-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"><rect x="2" y="6" width="13" height="12" rx="3"/><path d="M15 10l7-4v12l-7-4"/></svg></span>
            <button type="button" class="camera-start-button" onclick="toggleCamera()"><svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="m8 5 12 7-12 7z"/></svg><span>Start camera</span></button>
            <span>Live view from the printer</span>
          </div>
          <span class="camera-connecting-hint" role="status">Connecting</span>
          <button id="camera-button" class="cam-overlay" onclick="toggleCamera()" title="Start camera">Start camera</button>
          <button class="camera-fullscreen" onclick="toggleCameraFullscreen()" title="Fullscreen" aria-label="Fullscreen">⛶</button>
        </div>
        <div class="native-camera-row"><button id="native-camera-button" type="button" disabled onclick="toggleNativeCamera()">Share snapshots with Orca</button><span id="native-camera-state" role="status"></span></div>
      </section>
      </div>
      <div class="machine-group">
      <section class="card card-info">
        <div class="card-head">
          <span class="card-title">About Device</span>
          <button class="more-btn" onclick="toggleDeviceMenu(event)" title="Device options">&#8943;</button>
        </div>
        <div id="device-menu" class="device-menu">
          <button onclick="closeDeviceMenu();openFirmwareModal()">Firmware info</button>
          <button onclick="closeDeviceMenu();openDetailsModal()">Details</button>
          <button onclick="closeDeviceMenu();refreshPrinters()">Refresh printers</button>
          <button onclick="closeDeviceMenu();openAccountModal()">Account settings</button>
          <hr>
          <button class="danger-item" onclick="closeDeviceMenu();logoutAccount()">Disconnect</button>
        </div>
        <div class="device-card-body">
          <div class="device-preview" id="device-slide-icon">
            <svg width="100%" height="100%" aria-hidden="true"><use href="#printer-art"/></svg>
          </div>
          <div class="device-details" id="device-slide-0">
            <div class="device-title-row">
              <div class="device-name" id="info-name">-</div>
              <span class="badge" id="info-online-badge"><span class="dot" id="info-online-dot"></span><span id="info-online">-</span></span>
            </div>
            <div class="device-kv">
              <span class="k">Model</span><span class="v" id="info-model">-</span>
              <span class="k">CN</span><span class="v"><span id="info-id">-</span> <button class="copy-btn" onclick="copyDeviceCn()" title="Copy CN"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg></button></span>
              <span class="k">Firmware</span><span class="v" id="info-fw">-</span>
            </div>
          </div>
          <div class="device-details" id="device-slide-1" style="display:none">
            <div class="device-title-row">
              <div class="device-name" id="ace-name">ACE Pro</div>
              <span class="badge" id="ace-badge"><span class="dot"></span><span id="ace-status">Not connected</span></span>
            </div>
            <div class="device-kv">
              <span class="k">Firmware</span><span class="v" id="ace-fw">-</span>
              <span class="k">Temp</span><span class="v" id="ace-temp">--</span>
              <span class="k">Telemetry</span><span class="v" id="info-telemetry">Idle</span>
            </div>
          </div>
          <button class="device-slide-nav" onclick="setDeviceSlide(app.deviceSlide ? 0 : 1)" title="Switch device view" id="device-slide-arrow">&rsaquo;</button>
        </div>
        <div class="device-dots">
          <button class="device-dot-btn active" id="device-dot-0" onclick="setDeviceSlide(0)" title="Printer"></button>
          <button class="device-dot-btn" id="device-dot-1" onclick="setDeviceSlide(1)" title="ACE Pro"></button>
        </div>
      </section>
      <section class="card card-temps">
        <div class="card-head">
          <span class="card-title">Control</span>
          <span class="pill" id="printer-subtitle">Anycubic Cloud</span>
        </div>
        <div class="control-grid">
          <div class="control-tile" onclick="openControlModal()">
            <div class="metric-label">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v11"/><path d="M8 13h8l-2 5h-4z"/><path d="M12 18v4"/></svg>
              Nozzle
            </div>
            <div class="metric-val-row inline-val" id="ctrl-val-nozzle" onclick="editInlineControl(event, 'nozzle')" title="Click number to edit target">
              <div class="metric-val" id="temp-nozzle">--&deg;C</div>
              <div class="metric-sub" id="temp-nozzle-target"></div>
            </div>
            <div class="temp-bar"><span id="bar-nozzle"></span></div>
          </div>
          <div class="control-tile" onclick="openControlModal()">
            <div class="metric-label">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="13" width="18" height="4" rx="1"/><path d="M7 9c0-1.5 1-2 1-3.5"/><path d="M12 9c0-1.5 1-2 1-3.5"/><path d="M17 9c0-1.5 1-2 1-3.5"/></svg>
              Hotbed
            </div>
            <div class="metric-val-row inline-val" id="ctrl-val-bed" onclick="editInlineControl(event, 'bed')" title="Click number to edit target">
              <div class="metric-val" id="temp-bed">--&deg;C</div>
              <div class="metric-sub" id="temp-bed-target"></div>
            </div>
            <div class="temp-bar"><span id="bar-bed"></span></div>
          </div>
          <div class="control-tile" style="cursor:default">
            <div class="metric-label">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/></svg>
              Light
            </div>
            <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:4px">
              <span class="metric-val" id="light-state">Off</span>
              <button class="switch" id="light-switch" onclick="toggleLight()" title="Toggle printer light"><span class="switch-knob"></span></button>
            </div>
          </div>
          <div class="control-tile" onclick="openControlModal()">
            <div class="metric-label"><svg width="14" height="14" aria-hidden="true"><use href="#fan-art"/></svg>Model Fan</div>
            <div class="metric-val inline-val" id="fan-model" onclick="editInlineControl(event, 'fan_model')" title="Click number to edit">--</div>
            <div class="fan-meter" aria-hidden="true"><span id="bar-fan-model"></span></div>
          </div>
          <div class="control-tile" onclick="openControlModal()">
            <div class="metric-label"><svg width="14" height="14" aria-hidden="true"><use href="#fan-art"/></svg>Aux Fan</div>
            <div class="metric-val inline-val" id="fan-aux" onclick="editInlineControl(event, 'fan_aux')" title="Click number to edit">--</div>
            <div class="fan-meter" aria-hidden="true"><span id="bar-fan-aux"></span></div>
          </div>
          <div class="control-tile" onclick="openControlModal()">
            <div class="metric-label"><svg width="14" height="14" aria-hidden="true"><use href="#fan-art"/></svg>Exhaust</div>
            <div class="metric-val inline-val" id="fan-exhaust" onclick="editInlineControl(event, 'fan_exhaust')" title="Click number to edit">--</div>
            <div class="fan-meter" aria-hidden="true"><span id="bar-fan-exhaust"></span></div>
          </div>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:10px;padding-top:10px;border-top:1px solid var(--border)">
          <span class="metric-sub">Speed mode</span>
          <div id="speed-mode-group">
            <button type="button" class="step-btn" data-speed="1" onclick="setSpeedMode(1)">Quiet</button>
            <button type="button" class="step-btn active" data-speed="2" onclick="setSpeedMode(2)">Standard</button>
            <button type="button" class="step-btn" data-speed="3" onclick="setSpeedMode(3)">Sport</button>
          </div>
        </div>
      </section>
      </div>
      <section class="card" id="card-materials">
        <div class="card-head">
          <span class="card-title">Materials</span>
          <span class="pill">ACE</span>
        </div>
        <div class="seg-tabs">
          <button class="seg-tab locked" id="tab-spool" onclick="setMaterialTab(this, 'spool')">Spool</button>
          <button class="seg-tab active" id="tab-ace1" onclick="setMaterialTab(this, 'ace1')">ACE 1</button>
        </div>
        <div class="ace-tray" id="ace-tray"></div>
        <div class="drying-sep" id="drying-section">
          <div class="drying-row">
            <span class="dry-left"><span>Drying</span><span class="dry-chip" id="dry-chip">32&deg;C</span></span>
            <button class="switch" id="dry-switch" onclick="toggleDrying()" title="Toggle drying"><span class="switch-knob"></span></button>
          </div>
          <button class="dry-summary" id="dry-summary" onclick="openDryingModal()" style="display:none">
            <span><span class="k" style="color:var(--muted)">Drying temp</span><br><strong id="dry-temp-label">32&deg;C</strong> <span style="color:var(--muted)" id="dry-target-label">/ 55&deg;C</span></span>
            <span><span class="k" style="color:var(--muted)">Remaining</span><br><strong id="dry-time-label">8h</strong></span>
            <span style="color:var(--muted)">&rsaquo;</span>
          </button>
        </div>
      </section>
      <section class="card" id="card-axis">
        <div class="card-head">
          <span class="card-title">Axis Control</span>
        </div>
        <div class="step-switch">
          <button class="step-btn active" onclick="setAxisStep(this,1)">1 mm</button>
          <button class="step-btn" onclick="setAxisStep(this,5)">5 mm</button>
          <button class="step-btn" onclick="setAxisStep(this,15)">15 mm</button>
          <button class="step-btn" onclick="setAxisStep(this,50)">50 mm</button>
        </div>
        <div class="axis-stage">
          <div class="axis-group axis-xy">
            <div class="axis-group-label">XY</div>
          <div class="dpad">
            <button class="dpad-btn dpad-n" onclick="requestAxis('Y',+1)">Y+</button>
            <button class="dpad-btn dpad-w" onclick="requestAxis('X',-1)">X-</button>
            <button class="dpad-home" onclick="requestAxis('XY',0)" title="Home XY"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 10v10h14V10"/></svg></button>
            <button class="dpad-btn dpad-e" onclick="requestAxis('X',+1)">X+</button>
            <button class="dpad-btn dpad-s" onclick="requestAxis('Y',-1)">Y-</button>
          </div>
          </div>
          <div class="axis-group axis-z">
            <div class="axis-group-label">Z</div>
          <div class="z-rail">
            <button onclick="requestAxis('Z',-1)" title="Raise bed">↑ Z−</button>
            <button onclick="requestAxis('Z',0)" title="Home Z"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 10v10h14V10"/></svg></button>
            <button onclick="requestAxis('Z',+1)" title="Lower bed">↓ Z+</button>
          </div>
          </div>
        </div>
        <div id="motion-note" class="axis-hint">Home axes before moving. Check clearance.</div>
      </section>
    </div>
    <div class="analytics-row">
    <section class="card temperature-history" id="temperature-history">
      <div class="card-head">
        <span class="card-title">Temperature history</span>
        <div class="legend"><span id="legend-nozzle">Nozzle</span><span id="legend-bed">Hotbed</span></div>
        <span class="pill" id="chart-period">10 min</span>
      </div>
      <canvas id="plot"></canvas>
      <output id="sample-tip" hidden></output>
      <div class="chart-range"><span id="chart-start">−10 min</span><span id="chart-middle">−5 min</span><span>Now</span></div>
    </section>
    <section class="card quick-actions" aria-label="Quick actions">
      <div class="card-head"><span class="card-title">Quick actions</span></div>
      <div class="quick-grid">
        <button id="quick-controls" type="button" onclick="openControlModal()"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2" fill="var(--surface-2)"/><circle cx="16" cy="12" r="2" fill="var(--surface-2)"/><circle cx="10" cy="18" r="2" fill="var(--surface-2)"/></svg><span>Control settings</span></button>
        <button type="button" onclick="openDeviceDiagnostics()"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg><span>Diagnostics</span></button>
        <button type="button" onclick="openDetailsModal()"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><rect x="4" y="3" width="16" height="18" rx="3"/><path d="M8 8h8M8 12h8M8 16h5"/></svg><span>Details</span></button>
        <button type="button" onclick="refreshPrinters()"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20 7v5h-5M4 17v-5h5M5 8a8 8 0 0 1 14-1l1 5M4 12l1 5a8 8 0 0 0 14-1"/></svg><span>Refresh printers</span></button>
      </div>
    </section>
    </div>
  </main>
</div>

<div id="history-modal" class="modal-backdrop" onclick="if(event.target===this)closeHistoryModal()">
  <div class="modal wide" role="dialog" aria-modal="true" aria-labelledby="history-title">
    <div class="modal-head">
      <h2 id="history-title">Print history</h2>
      <button class="banner-close" onclick="closeHistoryModal()" title="Close">&times;</button>
    </div>
    <p id="history-description">Print jobs in your Anycubic Cloud account. Filters apply to the current page.</p>
    <div id="history-storage" class="history-storage" hidden>
      <div class="history-storage-label"><span>Cloud storage</span><span id="history-storage-value"></span></div>
      <div id="history-storage-track" class="history-storage-track" role="progressbar" aria-label="Cloud storage" aria-valuemin="0" aria-valuemax="100"><div id="history-storage-fill" class="history-storage-fill"></div></div>
    </div>
    <div class="history-filters">
      <label><span>Search by name</span><input id="history-search" type="search" maxlength="512" oninput="renderHistory()" onkeydown="if(event.key==='Enter'){event.preventDefault();searchAllCollections();}"></label>
      <button id="history-search-all" type="button" onclick="searchAllCollections()">Search all cloud files</button>
      <label id="history-printer-filter"><span>Printer</span><select id="history-printer" onchange="renderHistory()"></select></label>
      <label id="history-status-filter"><span>Status</span><select id="history-state-filter" onchange="renderHistory()"></select></label>
      <label id="history-format-filter"><span>Format</span><select id="history-format" onchange="renderHistory()"></select></label>
      <label class="history-order"><span>Sort</span><select id="history-sort" onchange="renderHistory()"></select></label>
    </div>
    <div class="history-scroll" id="history-scroll">
      <table class="history-table">
        <colgroup><col><col><col><col></colgroup>
        <thead><tr><th>File name</th><th id="history-column-2">Printer</th><th id="history-column-3">Created</th><th id="history-column-4">Status</th></tr></thead>
        <tbody id="history-list" aria-live="polite"></tbody>
      </table>
    </div>
    <div id="history-notice" role="status"></div>
    <div class="history-toolbar">
      <button id="cloud-upload-button" class="primary" onclick="q('cloud-upload-input').click()" hidden>Upload G-code / sliced 3MF</button>
      <input id="cloud-upload-input" type="file" accept=".gcode,.3mf" hidden onchange="beginCloudUpload(this)">
      <button id="history-refresh" onclick="requestHistory(app.history.page)">Refresh</button>
      <button id="history-search-exit" type="button" onclick="exitCollectionSearch()" hidden>Back to pages</button>
      <span id="history-count"></span>
      <button id="history-clear" type="button" onclick="clearHistoryFilters()">Clear filters</button>
      <span class="history-page" id="history-page-label"><span>Page</span> <b id="history-page">1</b></span>
      <button id="history-prev" onclick="requestHistory(app.history.page-1)">Previous</button>
      <button id="history-next" onclick="requestHistory(app.history.page+1)">Next</button>
    </div>
  </div>
</div>

<div id="details-modal" class="modal-backdrop" onclick="if(event.target===this)closeDetailsModal()">
  <div class="modal wide">
    <div class="modal-head">
      <h2>Details</h2>
      <button class="banner-close" onclick="closeDetailsModal()" title="Close">&times;</button>
    </div>
    <div class="details-grid">
      <div>
        <div class="device-preview" style="margin:0 auto 14px;width:110px;height:124px">
          <svg width="100%" height="100%" aria-hidden="true"><use href="#printer-art"/></svg>
        </div>
        <div class="details-stats">
          <div class="stat-row"><span class="k">Print time</span><span class="v" id="det-time">-</span></div>
          <div class="stat-row"><span class="k">Filament used</span><span class="v" id="det-filament">-</span></div>
          <div class="stat-row"><span class="k">Print count</span><span class="v" id="det-count">-</span></div>
        </div>
      </div>
      <div class="details-kv">
        <span class="k">Device name</span><span class="v" id="det-name">-</span>
        <span class="k">CN</span><span class="v"><span id="det-cn">-</span> <button class="copy-btn" onclick="copyDeviceCn()" title="Copy CN">&#10697;</button></span>
        <span class="k">Firmware</span><span class="v" id="det-fw">-</span>
        <span class="k">Model</span><span class="v" id="det-model">-</span>
        <span class="k">MAC address</span><span class="v" id="det-mac">-</span>
        <span class="k">Bind time</span><span class="v" id="det-bind">-</span>
      </div>
    </div>
  </div>
</div>

<div id="firmware-modal" class="modal-backdrop" onclick="if(event.target===this)closeFirmwareModal()">
  <div class="modal wide" style="max-width:520px">
    <div class="modal-head">
      <h2>Firmware info</h2>
      <button class="banner-close" onclick="closeFirmwareModal()" title="Close">&times;</button>
    </div>
    <div class="fw-card">
      <div class="device-preview" style="width:64px;height:72px">
        <svg width="100%" height="100%" aria-hidden="true"><use href="#printer-art"/></svg>
      </div>
      <div>
        <div class="device-name" id="fw-printer-name">-</div>
        <div class="metric-sub" id="fw-printer-model">-</div>
        <div style="margin-top:6px;font-weight:700" id="fw-printer-ver">-</div>
      </div>
    </div>
    <div class="fw-card" id="fw-ace-card">
      <div>
        <div class="device-name" id="fw-ace-name">ACE Pro</div>
        <div class="metric-sub" id="fw-ace-ver">-</div>
      </div>
    </div>
  </div>
</div>

<div id="material-modal" class="modal-backdrop" onclick="if(event.target===this)closeMaterialModal()">
  <div class="modal wide material-dialog" role="dialog" aria-modal="true" aria-labelledby="material-title">
    <div class="modal-head">
      <h2 id="material-title">Material settings</h2>
      <button class="banner-close" onclick="closeMaterialModal()" title="Close">&times;</button>
    </div>
    <div class="mat-modal-grid">
      <div class="material-preview-panel">
        <div class="spool-drum" id="mat-preview-drum"></div>
        <div style="font-weight:700" id="mat-preview-type">PETG</div>
        <div class="metric-sub" id="mat-preview-hex">#28302A</div>
        <div class="material-feed-actions">
          <button onclick="feedFilament('feed')">Feed</button>
          <button onclick="feedFilament('retract')">Retract</button>
        </div>
      </div>
      <div>
        <div class="field">
          <label>Material type</label>
          <div class="select-wrap" id="mat-select-wrap">
            <button type="button" class="select-trigger" id="mat-type-trigger" onclick="toggleMaterialMenu(event)">
              <span id="mat-type-label">PETG</span>
              <span style="color:var(--muted);font-size:10px">&#9662;</span>
            </button>
            <div class="select-menu" id="mat-type-menu"></div>
          </div>
        </div>
        <div class="field material-color-field">
          <label>Color</label>
          <div class="swatch-grid" id="mat-swatches"></div>
        </div>
      </div>
    </div>
    <div class="modal-actions" style="justify-content:flex-end">
      <div class="modal-right">
        <button onclick="closeMaterialModal()">Cancel</button>
        <button class="primary" onclick="saveMaterialSlot()">Save</button>
      </div>
    </div>
  </div>
</div>

<div id="drying-modal" class="modal-backdrop" onclick="if(event.target===this)closeDryingModal()">
  <div class="modal wide" style="max-width:560px">
    <div class="modal-head">
      <h2>Drying settings</h2>
      <button class="banner-close" onclick="closeDryingModal()" title="Close">&times;</button>
    </div>
    <div class="metric-sub">Popular materials</div>
    <div class="preset-grid" id="dry-presets"></div>
    <div class="dry-summary" style="cursor:default">
      <span><span class="k" style="color:var(--muted)">Drying temp (max 60&deg;C)</span><br><input id="dry-modal-temp-input" type="number" min="25" max="60" value="55" style="width:72px;padding:4px 8px;border-radius:6px;border:1px solid var(--border);background:var(--bg);color:var(--fg);font-weight:700"> &deg;C</span>
      <span><span class="k" style="color:var(--muted)">Duration</span><br><input id="dry-modal-hours-input" type="number" min="1" max="24" value="8" style="width:64px;padding:4px 8px;border-radius:6px;border:1px solid var(--border);background:var(--bg);color:var(--fg);font-weight:700"> h</span>
    </div>
    <div class="modal-actions" style="justify-content:flex-end">
      <div class="modal-right">
        <button onclick="closeDryingModal()">Cancel</button>
        <button class="primary" onclick="saveDryingSettings()">Save</button>
      </div>
    </div>
  </div>
</div>

<div id="control-modal" class="modal-backdrop" onclick="if(event.target===this)closeControlModal()">
  <div class="modal wide" style="max-width:640px">
    <div class="modal-head">
      <h2>Control</h2>
      <button class="banner-close" onclick="closeControlModal()" title="Close">&times;</button>
    </div>
    <div class="ctrl-modal-grid">
      <div class="device-preview" style="margin:0 auto;width:130px;height:146px">
        <svg width="100%" height="100%" aria-hidden="true"><use href="#printer-art"/></svg>
      </div>
      <div class="ctrl-rows">
        <div class="ctrl-row"><span class="metric-label">Nozzle</span><div class="ctrl-input-wrap"><input id="cm-nozzle" type="number" min="0" max="320" value="0"><span class="ctrl-hint" id="cm-nozzle-hint">Max 320&deg;C</span><span class="ctrl-unit">&deg;C</span></div></div>
        <div class="ctrl-row"><span class="metric-label">Model Fan</span><div class="ctrl-input-wrap"><input id="cm-fan-model" type="number" min="0" max="100" value="0"><span class="ctrl-unit">%</span></div></div>
        <div class="ctrl-row"><span class="metric-label">Exhaust Fan</span><div class="ctrl-input-wrap"><input id="cm-fan-exhaust" type="number" min="0" max="100" value="0"><span class="ctrl-unit">%</span></div></div>
        <div class="ctrl-row"><span class="metric-label">Aux Fan</span><div class="ctrl-input-wrap"><input id="cm-fan-aux" type="number" min="0" max="100" value="0"><span class="ctrl-unit">%</span></div></div>
        <div class="ctrl-row"><span class="metric-label">Hotbed</span><div class="ctrl-input-wrap"><input id="cm-bed" type="number" min="0" max="120" value="0"><span class="ctrl-hint" id="cm-bed-hint">Max 120&deg;C</span><span class="ctrl-unit">&deg;C</span></div></div>
        <div class="ctrl-row"><span class="metric-label">Chamber</span><div class="ctrl-input-wrap"><input id="cm-chamber" type="number" min="0" max="65" value="0"><span class="ctrl-hint">65&deg;C</span><span class="ctrl-unit">&deg;C</span></div></div>
      </div>
    </div>
    <div class="modal-actions" style="justify-content:flex-end">
      <div class="modal-right">
        <button onclick="closeControlModal()">Cancel</button>
        <button class="primary" onclick="saveControlModal()">Save</button>
      </div>
    </div>
  </div>
</div>

<div id="motion-modal" class="modal-backdrop">
  <div class="modal">
    <h2 id="move-title"></h2>
    <p id="repeat-info"></p>
    <p>Check that the printer is idle and the bed is clear. Home the axis before jogging it.</p>
    <div class="modal-actions">
      <button onclick="finishMove(false)">Cancel</button>
      <button class="primary" onclick="finishMove(true)">Confirm movement</button>
    </div>
  </div>
</div>
<div id="panel-settings-modal" class="modal-backdrop" onclick="if(event.target===this)closePanelSettings()">
  <div class="modal account-dialog" role="dialog" aria-modal="true" aria-labelledby="panel-settings-title">
    <div class="modal-head">
      <h2 id="panel-settings-title">Panel settings</h2>
      <button class="banner-close" onclick="closePanelSettings()" title="Close">&times;</button>
    </div>
    <div class="settings-section">
      <h3>Appearance</h3>
      <div class="appearance-settings">
        <label for="appearance-theme">Panel appearance</label>
        <select id="appearance-theme" onchange="setPanelTheme(this.value)">
          <option value="dark">Mission Control dark</option>
          <option value="light">Mission Control light</option>
          <option value="graphite">Graphite</option>
          <option value="nebula">Nebula</option>
          <option value="amber">Amber</option>
          <option value="forest">Forest</option>
          <option value="arctic">Arctic</option>
        </select>
      </div>
      <div class="theme-swatches" aria-label="Theme preview">
        <i style="background:var(--canvas)"></i><i style="background:var(--surface)"></i>
        <i style="background:var(--surface-elevated)"></i><i style="background:var(--accent)"></i>
        <i style="background:var(--nozzle)"></i><i style="background:var(--bed)"></i>
      </div>
      <div class="appearance-settings"><label for="settings-density">Interface density</label>
        <select id="settings-density" onchange="setPanelPreference('density',this.value)"><option value="normal">Standard</option><option value="compact">Compact</option></select></div>
      <div class="appearance-settings"><label for="settings-motion">Animations</label>
        <select id="settings-motion" onchange="setPanelPreference('motion',this.value)"><option value="system">System preference</option><option value="reduced">Reduced motion</option></select></div>
      <div class="appearance-settings"><label for="settings-language">Interface language</label>
        <select id="settings-language" onchange="if(russian !== (this.value==='ru')) switchLanguage()"><option value="en">English</option><option value="ru">Русский</option></select></div>
    </div>
    <div class="settings-section">
      <h3>Camera</h3>
      <div class="appearance-settings"><label for="settings-camera-fit">Video scaling</label>
        <select id="settings-camera-fit" onchange="setPanelPreference('cameraFit',this.value)"><option value="contain">Entire frame</option><option value="cover">Fill viewport (crop)</option></select></div>
      <div class="appearance-settings"><label for="settings-camera-info">Frame resolution label</label>
        <select id="settings-camera-info" onchange="setPanelPreference('cameraInfo',this.value)"><option value="show">Show</option><option value="hide">Hide</option></select></div>
    </div>
    <div class="settings-section">
      <h3>Telemetry</h3>
      <div class="appearance-settings"><label for="settings-chart">Temperature history interval</label>
        <select id="settings-chart" onchange="setPanelPreference('chart',this.value)"><option value="5">5 min</option><option value="10">10 min</option><option value="30">30 min</option></select></div>
      <p>Longer history accumulates after selection. Changing the interval never sends printer commands.</p>
    </div>
    <p>Changes apply immediately and are saved on this device.</p>
    <div class="modal-actions"><button type="button" onclick="resetPanelSettings()">Reset appearance and display</button><button class="primary" onclick="closePanelSettings()">Done</button></div>
  </div>
</div>
<div id="account-modal" class="modal-backdrop" onclick="if(event.target===this)closeAccountModal()">
  <div class="modal account-dialog" role="dialog" aria-modal="true" aria-labelledby="account-title">
    <div class="modal-head">
      <h2 id="account-title">Anycubic Cloud Account</h2>
      <button class="banner-close" onclick="closeAccountModal()" title="Close">&times;</button>
    </div>
    <div class="account-profile">
      <span class="account-avatar" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="8" r="3.5"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></svg></span>
      <div class="account-profile-text"><span id="account-profile-status" class="metric-sub">Not connected</span><strong id="account-profile-email"></strong></div>
    </div>
    <p>Sign in on the official Anycubic Cloud page. Your password is never sent to this plugin.</p>
    <div class="permission-note">
      <strong>Permissions</strong>
      <p>For stable operation, enable Full access in Plugins → AnySharik → Permissions if you trust this plugin. This bypasses some OrcaSlicer permission checks.</p>
    </div>
    <details class="permission-note" id="support-diagnostics">
      <summary>Connection diagnostics</summary>
      <p>Local report without account or printer identifiers.</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">
        <button type="button" onclick="requestDiagnostics()">Refresh report</button>
        <button type="button" id="diagnostics-copy" onclick="copyDiagnostics()" disabled>Copy report</button>
      </div>
      <textarea id="diagnostics-report" aria-label="Connection diagnostics" readonly rows="6" style="width:100%;box-sizing:border-box;resize:vertical;font:12px monospace"></textarea>
    </details>
    <div class="modal-actions">
      <button class="danger" onclick="logoutAccount()">Disconnect</button>
      <div class="modal-right">
        <button onclick="closeAccountModal()">Cancel</button>
        <button class="primary" onclick="startBrowserLogin()">Sign in</button>
      </div>
    </div>
  </div>
</div>

<script>
const q = id => document.getElementById(id);
const ru = {
  "Done":"Готово",
  "Update available":"Доступно обновление",
  "Update AnySharik through File → Plugins in OrcaSlicer.":"Обновите AnySharik через Файл → Плагины в OrcaSlicer.",
  "Quick actions":"Быстрые действия","Diagnostics":"Диагностика",
  "Appearance":"Внешний вид","Graphite":"Графит","Nebula":"Туманность","Amber":"Янтарь","Forest":"Лес","Arctic":"Арктика",
  "Interface density":"Плотность интерфейса","Standard":"Стандартная","Compact":"Компактная","Animations":"Анимации","System preference":"Как в системе","Reduced motion":"Минимум анимаций",
  "Interface language":"Язык интерфейса","Video scaling":"Масштабирование видео","Entire frame":"Весь кадр","Fill viewport (crop)":"Заполнить область (обрезка)",
  "Frame resolution label":"Разрешение кадра","Show":"Показывать","Hide":"Скрывать","Telemetry":"Телеметрия","Temperature history interval":"Период истории температур",
  "5 min":"5 мин","30 min":"30 мин","Longer history accumulates after selection. Changing the interval never sends printer commands.":"История накапливается после выбора периода. Изменение периода не отправляет команды принтеру.",
  "Reset appearance and display":"Сбросить оформление и отображение",
  "Panel settings":"Настройки панели","Changes apply immediately and are saved on this device.":"Изменения применяются сразу и сохраняются на этом устройстве.",
  "Panel appearance":"Оформление панели","Mission Control dark":"Mission Control · тёмная","Mission Control light":"Mission Control · светлая",
  "Control settings":"Настройки управления","Choose a cloud file":"Выбрать файл для печати",
  "Open print history":"Открыть историю печати",
  "Live view from the printer":"Прямой эфир с принтера",
  "Connection diagnostics":"Диагностика соединения",
  "Local report without account or printer identifiers.":"Локальный отчёт без идентификаторов аккаунта и принтера.",
  "Refresh report":"Обновить отчёт","Copy report":"Копировать отчёт",
  "Report copied":"Отчёт скопирован","Select and copy the report":"Выделите и скопируйте отчёт",
  "Loading diagnostics…":"Получение диагностики…",
  "Share snapshots with Orca":"Снимки в OrcaSlicer","Stop sharing snapshots":"Остановить передачу снимков",
  "Local snapshots enabled":"Локальные снимки включены",
  "Native snapshots unavailable in this OrcaSlicer version":"Штатные снимки недоступны в этой версии OrcaSlicer",
  "Cannot start local camera snapshots":"Не удалось запустить локальные снимки камеры",
  "Cloud print options":"Параметры печати",
  "Bed leveling before print":"Калибровка стола",
  "Flow calibration before print":"Калибровка потока",
  "Record timelapse":"Запись таймлапса",
  "Refresh material sources":"Обновить материалы",
  "Invalid cloud print options.":"Некорректные параметры облачной печати.",
  "Upload G-code / sliced 3MF":"Загрузить G-code / нарезанный 3MF",
  "Choose a non-empty G-code or sliced G-code.3MF file up to 128 MiB":"Выберите непустой G-code или нарезанный G-code.3MF до 128 МиБ",
  "Choose a sliced 3MF containing exactly one G-code plate":"Выберите нарезанный 3MF с одной пластиной G-code",
  "Extracted G-code exceeds the upload limit or is empty":"Извлечённый G-code пуст или превышает лимит загрузки",
  "Invalid sliced 3MF archive":"Некорректный архив нарезанного 3MF",
  "Checking material sources…":"Проверка источников пластика…",
  "Cannot verify material sources. Refresh and try again.":"Не удалось проверить источники пластика. Обновите список и повторите попытку.",
  "No compatible material source":"Нет подходящего источника пластика",
  "Material unknown":"Материал неизвестен",
  "External spool material does not match the cloud file.":"Материал внешней катушки не соответствует файлу.",
  "Search all cloud files":"Поиск по всему облаку",
  "Search all print history":"Поиск по всей истории",
  "Cancel search":"Отменить поиск",
  "Back to pages":"Вернуться к страницам",
  "Active search":"Активный поиск",
  "Run a new search to look beyond these results.":"Запустите новый поиск, чтобы искать за пределами этих результатов.",
  "Search results across print history pages. Filters apply to the results.":"Результаты поиска по всей истории. Фильтры действуют на найденные задания.",
  "No matching jobs in history search":"В истории не найдено подходящих заданий",
  "Search results across cloud pages. Check the file before printing.":"Результаты поиска по страницам облака. Проверьте файл перед печатью.",
  "Search limit reached. Results may be incomplete. Use a more specific name or browse cloud pages.":"Достигнут лимит поиска. Результаты могут быть неполными. Уточните имя или просмотрите страницы облака.",
  "No matching files in cloud search":"В результатах поиска нет подходящих файлов",
  "Cloud files in your Anycubic account. Use Search all cloud files to search beyond the current page.":"Облачные файлы аккаунта Anycubic. Для поиска за пределами текущей страницы нажмите «Поиск по всему облаку».",
  "Cannot verify printer status. File deletion blocked.":"Не удалось проверить состояние принтеров. Удаление файла заблокировано.",
  "This file is used by an active print. File deletion blocked.":"Файл используется активным заданием. Удаление заблокировано.",
  "Cloud file deletion is in progress. Please retry.":"Выполняется удаление облачного файла. Повторите попытку.",
  "Find in cloud":"Найти в облаке","Clear filters":"Сбросить фильтры",
  "Newest first":"Сначала новые","Oldest first":"Сначала старые",
  "Searching saved files by name. Check the file before printing.":"Поиск сохранённых файлов по имени. Проверьте файл перед печатью.",
  "Permissions":"Разрешения","Layers":"Слои","ETA":"Завершение","Print progress":"Прогресс печати",
  "Preparing file…":"Подготовка файла…","Upload G-code":"Загрузить G-code","Uploading file…":"Загрузка файла…","File uploaded to Anycubic Cloud.":"Файл загружен в Anycubic Cloud.",
  "Choose a non-empty G-code file up to 128 MiB":"Выберите непустой G-code размером до 128 МиБ",
  "Cloud upload failed. Refresh the file list before retrying.":"Не удалось загрузить файл. Обновите список перед повторной попыткой.",
  "Print from cloud":"Печать из облака","Confirm print":"Подтвердить печать","Select printer":"Выберите принтер","Select material source":"Выберите источник пластика",
  "Confirm that this single-material G-code matches the selected Kobra S1, nozzle and loaded filament, and the bed is clear.":"Подтвердите, что одноцветный G-code соответствует выбранному Kobra S1, соплу и загруженному пластику, а стол свободен.",
  "Check printer status before retrying.":"Перед повторной попыткой проверьте состояние принтера.",
  "Starting cloud print…":"Запуск печати из облака…","Cloud print started.":"Печать из облака запущена.",
  "Cloud printing currently supports ready G-code for Kobra S1 only.":"Пока поддерживается запуск готового G-code для Kobra S1.",
  "Select the installed material source.":"Выберите установленный источник пластика.","ACE material does not match the cloud file.":"Материал ACE не соответствует файлу.",
  "Cloud account or file list changed. Please retry.":"Аккаунт или список файлов изменился. Обновите список.",
  "Delete file":"Удалить файл","Delete permanently":"Удалить навсегда","Keep file":"Оставить файл",
  "Delete this file from Anycubic Cloud? This cannot be undone. Do not delete files used by active print jobs.":"Удалить этот файл из Anycubic Cloud? Действие необратимо. Не удаляйте файлы активных заданий печати.",
  "Deleting…":"Удаление…","Cloud file deleted.":"Облачный файл удалён.",
  "File list changed. Refresh and try again.":"Список файлов изменился. Обновите его и повторите попытку.",
  "Deletion not confirmed. Refresh the list before trying again.":"Удаление не подтверждено. Обновите список перед повторной попыткой.",
  "Cloud storage":"Облачное хранилище","Storage information unavailable":"Нет данных о хранилище","Free":"Свободно",
  "All formats":"Все форматы","Sort":"Сортировка","Cloud order":"Порядок облака","Name A–Z":"Имя А–Я","Largest first":"Сначала крупные",
  "Estimated print time":"Расчётное время печати","Layer height":"Высота слоя","Dimensions":"Размеры модели","Filament length":"Длина пластика",
  "Cloud files":"Облачные файлы","Cloud files in your Anycubic account. Search applies to the current page.":"Облачные файлы аккаунта Anycubic. Поиск действует на текущую страницу.",
  "Size":"Размер","Format":"Формат","Uploaded":"Дата загрузки","Loading cloud files…":"Загрузка облачных файлов…","Unable to load cloud files":"Не удалось загрузить облачные файлы","No files on this page.":"На этой странице нет файлов.","No matching files":"Нет подходящих файлов",
  "For stable operation, enable Full access in Plugins → AnySharik → Permissions if you trust this plugin. This bypasses some OrcaSlicer permission checks.":"Для стабильной работы включите «Полный доступ» в Плагины → AnySharik → Разрешения, если доверяете плагину. Этот режим обходит часть проверок разрешений OrcaSlicer.",
  "Print history":"История печати","Print jobs in your Anycubic Cloud account. Filters apply to the current page.":"Задания аккаунта Anycubic Cloud. Фильтры действуют на текущую страницу.",
  "Search by name":"Поиск по названию","All printers":"Все принтеры","All statuses":"Все статусы","File name":"Имя файла","Created":"Дата создания","Status":"Статус",
  "No matching jobs":"Нет подходящих заданий","Shown":"Показано",
  "Refresh":"Обновить","Page":"Страница","Previous":"Назад","Next":"Далее",
  "Loading print history…":"Загрузка истории печати…","No print jobs on this page.":"На этой странице нет заданий.",
  "Unable to load print history":"Не удалось загрузить историю печати","Unknown":"Неизвестно",
  "Unknown file":"Неизвестный файл","Unknown printer":"Неизвестный принтер",
  "Preparing":"Подготовка","Stopped":"Остановлено","Active job":"Активное задание",
  "Raise bed":"Поднять стол","Lower bed":"Опустить стол",
  "Max 320°C":"До 320°C","Max 120°C":"До 120°C","Waiting for Anycubic sign-in...":"Ожидание входа…",
  "Command 'pause' sent.":"Запрошена пауза.","Command 'resume' sent.":"Запрошено продолжение печати.",
  "Command 'stop' sent.":"Отправлен запрос отмены печати.","Print cancelled.":"Печать отменена.",
  "ACE Pro drying stopped.":"Сушка остановлена.",
  "Retracting filament.":"Выгрузка пластика.","Chamber target is not supported by Cloud API.":"Облако не поддерживает настройку температуры камеры.",
  "Select an ACE Pro slot (1-4) to feed filament.":"Выберите слот ACE Pro для подачи пластика.",
  "ACE Pro is not connected to this printer.":"ACE Pro не подключён.",
  "External spool holder is unavailable while ACE 1 is connected.":"Внешняя катушка недоступна при подключённом ACE 1.",
  "Cloud Printers":"Принтеры","Refresh printers":"Обновить список","Connect your account to load printers.":"Войдите, чтобы увидеть принтеры.",
  "No printers found in this account.":"В аккаунте нет принтеров.","Connected":"Подключено","Not connected":"Нет подключения",
  "No printer selected":"Принтер не выбран","Telemetry idle":"Ожидание данных","Idle":"Простой","No active print":"Нет активной печати",
  "Waiting for status":"Ожидание статуса","Pause":"Пауза","Resume":"Продолжить",
  "Cancel print":"Отменить печать","Confirm cancellation":"Подтвердить отмену",
  "Online":"В сети","Offline":"Не в сети","Printer Offline":"Не в сети","Printer is offline":"Принтер не в сети","Disconnected":"Отключено",
  "Ready":"Готов","Printing":"Печать","Paused":"Пауза","Heating":"Нагрев","Completed":"Готово","Error":"Ошибка",
  "Control":"Управление","Nozzle":"Сопло","Hotbed":"Стол","Light":"Подсветка","Off":"Выкл.","On":"Вкл.",
  "Model Fan":"Обдув","Aux Fan":"Доп. обдув","Exhaust":"Вытяжка","Speed mode":"Скорость","Quiet":"Тихо","Standard":"Обычно","Sport":"Спорт",
  "About Device":"Об устройстве","Firmware info":"О прошивке","Details":"Подробности","Account settings":"Настройки аккаунта",
  "Disconnect":"Выйти","Model":"Модель","Firmware":"Прошивка","Temp":"Темп.","Telemetry":"Телеметрия","Camera":"Камера",
  "Press ▶ to start":"Нажмите ▶ для запуска",
  "Light command sent. Waiting for printer.":"Команда подсветки отправлена. Ожидание принтера.",
  "Light state not confirmed":"Состояние подсветки не подтверждено",
  "Camera connection failed":"Не удалось подключить камеру","Camera connection timed out":"Время подключения камеры истекло",
  "Camera stopped":"Камера выключена","Start camera":"Включить камеру","Stop camera":"Выключить камеру",
  "Fullscreen":"На весь экран","Live":"В эфире",
  "Materials":"Материалы","Spool":"Катушка","Drying":"Сушка","Drying temp":"Температура сушки","Remaining":"Осталось",
  "Axis Control":"Перемещение осей","Print time":"Время печати","Filament used":"Расход пластика","Print count":"Заданий",
  "Device name":"Имя устройства","MAC address":"MAC-адрес","Bind time":"Дата привязки","Material settings":"Настройки материала",
  "Feed":"Подать","Retract":"Выгрузить","Material type":"Материал","Color":"Цвет","Cancel":"Отмена","Save":"Сохранить",
  "Drying settings":"Настройки сушки","Popular materials":"Материалы","Drying temp (max 60°C)":"Температура сушки (до 60°C)",
  "Duration":"Длительность","h":"ч","Exhaust Fan":"Вытяжка","Chamber":"Камера","Empty":"Пусто","Not detected":"Не обнаружено",
  "Anycubic Cloud Account":"Аккаунт Anycubic Cloud","Sign in on the official Anycubic Cloud page. Your password is never sent to this plugin.":"Войдите на сайте Anycubic Cloud. Плагин не получает ваш пароль.",
  "Sign in":"Войти","Sign in to Anycubic Cloud":"Вход в Anycubic Cloud","Sign in is required before you can use printer controls.":"Войдите, чтобы управлять принтерами.",
  "Waiting for the official Anycubic sign-in window...":"Ожидание окна входа Anycubic…","Waiting for Anycubic Cloud sign-in...":"Ожидание входа в Anycubic Cloud…",
  "Cloud connection unavailable. Retrying automatically.":"Облако недоступно. Повторное подключение выполняется автоматически.",
  "Cloud login expired":"Войдите в облако повторно","Connected to Anycubic Cloud.":"Вход в Anycubic Cloud выполнен.",
  "Disconnected from Anycubic Cloud.":"Вы вышли из Anycubic Cloud.","Refreshing printer list...":"Обновление списка принтеров…",
  "Dismiss":"Скрыть","Click number to edit target":"Нажмите для изменения цели","Toggle printer light":"Подсветка","Click number to edit":"Нажмите для изменения",
  "Device options":"Параметры устройства","Copy CN":"Скопировать CN","Switch device view":"Сменить устройство","Printer":"Принтер",
  "Toggle drying":"Включить или выключить сушку","Home XY":"Парковка XY","Home Z":"Парковка Z","Home ":"Парковка ","Close":"Закрыть","External spool":"Внешняя катушка",
  "Temperature":"Температура","Temperature history":"История температуры","10 min":"10 мин","−10 min":"−10 мин","−5 min":"−5 мин","Now":"Сейчас","1 mm":"1 мм","5 mm":"5 мм","15 mm":"15 мм","50 mm":"50 мм"," mm":" мм",
  "Home axes before moving. Check clearance.":"Сначала припаркуйте оси. Убедитесь, что путь свободен.",
  "Requires a connected, idle Kobra S1.":"Доступно для Kobra S1 в сети вне печати.",
  "Waiting for motion status.":"Ожидание статуса перемещения.",
  "Motion status expired. Refresh the printer.":"Статус перемещения устарел. Обновите принтер.",
  "Printer has not confirmed motion availability.":"Принтер не подтвердил доступность перемещения.",
  "Motion unavailable during an active job.":"Перемещение недоступно при активном задании.",
  "Check that the printer is idle and the bed is clear. Home the axis before jogging it.":"Убедитесь, что принтер простаивает, а стол свободен. Перед перемещением выполните парковку оси.",
  "Confirm movement":"Подтвердить движение","Motion requested. Check the printer.":"Команда отправлена. Проверьте принтер.",
  "Axis control requires an idle, connected Kobra S1":"Для движения нужен свободный Kobra S1 в сети.",
  "Motion was not acknowledged. Check the printer.":"Нет подтверждения движения. Проверьте принтер.",
  "Printer changed. Please retry.":"Выбран другой принтер. Повторите действие.",
  "Cloud operation failed":"Не удалось выполнить команду","Printer offline":"Принтер не в сети",
  "Open Anycubic Cloud ↗":"Открыть Anycubic Cloud ↗","Use the Anycubic app for live video. This panel does not receive the stream.":"Для просмотра видео используйте приложение Anycubic. Панель не получает видеопоток.",
  "Cloud · HTTPS":"Облако · HTTPS","MQTT live":"MQTT · онлайн","MQTT connecting":"Подключение MQTT","Connecting":"Подключение",
  "Client certificate required":"сервер запросил клиентский сертификат",
  "TLS handshake failed":"не удалось согласовать TLS",
  "TLS handshake failed. No client certificate configured":"не удалось согласовать TLS. Клиентский сертификат не настроен",
  "Broker rejected sign-in":"брокер отклонил авторизацию",
  "Cannot load certificate files":"не удалось загрузить сертификаты",
  "Server certificate verification failed":"сертификат сервера не прошёл проверку",
  "Cloud reconnecting":"Восстановление связи с облаком",
  "Cloud status unavailable":"Статус из облака недоступен",
  "No fresh data":"Данные устарели","Checking status":"Получение статуса","TLS unavailable":"Ошибка TLS",
  "Connected, awaiting data":"Подключено, ожидание данных","Reconnecting":"Повтор подключения","Disabled":"Отключено"
};
let russian = navigator.language.toLowerCase().startsWith("ru");
try { const saved = localStorage.getItem("anysharik.language"); if (saved) russian = saved === "ru"; } catch {}
const t = text => russian && Object.hasOwn(ru,text) ? ru[text] : text;
// Several English labels share one Russian translation (e.g. Camera and Chamber).
const originalLabels = new WeakMap();
function translateLabels() {
  document.documentElement.lang = russian ? "ru" : "en";
  q("language").textContent = russian ? "EN" : "RU";
  const labels = russian ? ru : Object.fromEntries(Object.entries(ru).map(([key,value]) => [value,key]));
  const walk = document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const node = walk.currentNode, label = node.data.trim();
    if (!label || !Object.hasOwn(labels,label) || node.parentElement.closest("script,.printer-name,.printer-model,#printer-title,#job-file,#info-name,#auth-label,#account-profile-email,#move-title,#history-list,#history-count,#history-printer,#history-state-filter,#history-format,#history-sort,#history-storage-value,#history-notice")) continue;
    if (russian) originalLabels.set(node, label);
    const original = originalLabels.get(node);
    const translated = !russian && ru[original] === label ? original : labels[label];
    if (translated !== label) node.data = node.data.replace(label,translated);
  }
  document.querySelectorAll("[title]").forEach(el => {
    if (!Object.hasOwn(labels,el.title)) return;
    if (russian) originalLabels.set(el, el.title);
    const original = originalLabels.get(el);
    el.title = !russian && ru[original] === el.title ? original : labels[el.title];
  });
}
function switchLanguage() {
  russian = !russian;
  try { localStorage.setItem("anysharik.language",russian ? "ru" : "en"); } catch {}
  translateLabels();
  if (app.lastStatus) renderStatus(app.lastStatus,app.live);
  if (russian) translateLabels();
  plotTemperatures();
  updateMotion();
  showTransport();
  if (q("history-modal").classList.contains("open")) renderHistory();
  q("settings-language").value=russian?"ru":"en";
}
const MATERIAL_TYPES = ["PLA", "PLA+", "PLA Silk", "PETG", "ABS", "ASA", "TPU", "PA", "PC", "Empty"];
const SWATCHES = ["#28302A","#F2F4F7","#EEDEC9","#B6BCC4","#858A94","#D91E18","#DF4C73","#F493A7","#F36D21","#F2B705","#784B32","#5BA64B","#1E54A8","#42BCE6"];
const DRY_PRESETS = [
  { name: "PLA", temp: 45, hours: 4 },
  { name: "PLA-CF", temp: 55, hours: 8 },
  { name: "PETG", temp: 55, hours: 8 },
  { name: "TPU", temp: 55, hours: 8 },
  { name: "ASA", temp: 55, hours: 8 },
  { name: "ABS", temp: 55, hours: 8 },
  { name: "PA", temp: 55, hours: 12 },
  { name: "PC", temp: 55, hours: 12 },
];
const app = {
  auth: false, refreshRetry: false, refreshRetryAt: 0, pollRetryAt: 0, email: "", printers: [], selected: 0, cancelArmed: false, cancelTimer: null, bannerTimer: null, deviceSlide: 0,
  matTab: "ace1", editSlot: 0, draftType: "PETG", draftColor: "#28302A",
  externalSpool: { type: "Empty", color: "" },
  slots: [],
  drying: { on: false, cur: null, target: 55, hours: 8, preset: "PETG" },
  targets: {}, fanAt: {}, controlDraft: null,
  lastStatus: null,
  historyMode: "history",
  fileDelete: {index:null, pending:false, notice:""},
  filePrint: {index:null,pending:false},
  fileUpload: {file:null,pending:false},
  cloudStorage: null,
  history: { request: 0, page: 1, entries: [], loading: false, error: false, hasMore: false },
  editingInline: false,
};

function esc(v) {
  return String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function openHistoryModal(mode="history", search="") {
  if (!app.auth) return;
  app.historyMode = mode === "files" ? "files" : "history";
  app.cloudStorage = null;
  app.fileDelete = {index:null,pending:false,notice:""};
  app.filePrint = {index:null,pending:false};
  app.fileUpload = {file:null,pending:false};
  q("history-modal").classList.add("open");
  resetHistoryFilters();
  q("history-search").value = typeof search === "string" ? search : "";
  requestHistory(1, app.historyMode === "files" ? q("history-search").value.trim() : "");
  q("history-search").focus();
}
function closeHistoryModal() {
  if (q("history-modal").classList.contains("open"))
    orca.postMessage({action:"collection_close",request_id:app.history.request});
  q("history-modal").classList.remove("open");
  app.cloudStorage = null;
  app.fileDelete = {index:null,pending:false,notice:""};
  app.filePrint = {index:null,pending:false};
  app.fileUpload = {file:null,pending:false};
  const request = app.history.request + 1;
  app.history = { request, page: 1, entries: [], loading: false, error: false, hasMore: false };
  resetHistoryFilters();
  renderHistory();
}
function collectionBusy() {
  return app.fileDelete.pending || app.filePrint.pending || app.fileUpload.pending;
}
function searchAllCollections() {
  if (collectionBusy() || app.history.loading) return;
  const query = q("history-search").value.trim();
  if (query) requestHistory(1,query);
}
function exitCollectionSearch() {
  if (!app.auth || collectionBusy() || !app.history.query) return;
  q("history-search").value = "";
  requestHistory(1,"");
}
function requestHistory(page, query=app.history.query || "") {
  if (!app.auth || collectionBusy() || !Number.isInteger(page) || page < 1 || page > 10000) return;
  app.fileDelete.index = null;
  app.filePrint.index = null;
  app.fileDelete.notice = "";
  orca.postMessage({action:"collection_close",request_id:app.history.request});
  query = String(query).trim().slice(0,512);
  if (query) page = 1;
  app.history = {request:app.history.request+1, page, query, entries:[], loading:true, error:false, hasMore:false, limited:false};
  q("history-scroll").scrollTop = 0;
  renderHistory();
  orca.postMessage({action:app.historyMode, page, query, request_id:app.history.request});
}
function historyDate(value) {
  const raw = String(value || "");
  if (!/^\d{10}(?:\d{3})?$/.test(raw)) return raw;
  const date = new Date(Number(raw)*(raw.length===10 ? 1000 : 1));
  return Number.isNaN(date.getTime()) ? raw : date.toLocaleString(russian ? "ru-RU" : "en");
}
function resetHistoryFilters() {
  q("history-search").value = "";
  q("history-printer").value = "";
  q("history-state-filter").value = "";
  q("history-format").value = "";
  q("history-sort").value = "";
}
function historySearchName(name) {
  return String(name || "").trim().replace(/\.(?:gcode\.3mf|gcode|3mf)$/i,"");
}
function findHistoryFile(entry) {
  if (!app.auth || collectionBusy() || !entry.name) return;
  const name = historySearchName(entry.name);
  if (!name) return;
  openHistoryModal("files", name);
  app.fileDelete.notice = "Searching saved files by name. Check the file before printing.";
  q("history-notice").textContent = t(app.fileDelete.notice);
}
function historySortTime(value) {
  const raw = String(value || "").trim();
  if (/^\d{10}(?:\d{3})?$/.test(raw)) return Number(raw)*(raw.length===10 ? 1000 : 1);
  if (!/^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$/.test(raw)) return null;
  const time = Date.parse(raw.replace(" ","T"));
  return Number.isFinite(time) ? time : null;
}
function clearHistoryFilters() {
  if (collectionBusy()) return;
  resetHistoryFilters();
  if (app.history.query) requestHistory(1,"");
  else renderHistory();
}
function historyOptions(select, options, fallback) {
  const previous = select.value;
  select.replaceChildren();
  select.add(new Option(t(fallback),""));
  for (const [value,label] of options) select.add(new Option(label,value));
  if (previous && !options.some(([value]) => value === previous))
    select.add(new Option(previous,previous));
  select.value = previous;
}
function formatHistoryBytes(n) {
  if (!Number.isFinite(n)) return "—";
  const units = ["B","KB","MB","GB","TB","PB"];
  let i = 0;
  while (n >= 1000 && i < units.length - 1) { n /= 1000; i++; }
  return new Intl.NumberFormat(russian ? "ru-RU" : "en", {maximumFractionDigits:2}).format(n) + " " + units[i];
}
function renderCloudStorage(files) {
  q("history-storage").hidden = !files;
  const quota = app.cloudStorage;
  const valid = quota && Number.isFinite(quota.used) && Number.isFinite(quota.total) && quota.total > 0;
  const percent = valid ? Math.min(100, Math.max(0, 100 * quota.used / quota.total)) : 0;
  q("history-storage-value").textContent = valid
    ? formatHistoryBytes(quota.used) + " / " + formatHistoryBytes(quota.total) + " · " + t("Free") + ": " + formatHistoryBytes(Math.max(0, quota.total-quota.used))
    : t("Storage information unavailable");
  q("history-storage-track").hidden = !valid;
  q("history-storage-track").setAttribute("aria-valuenow", Math.round(percent));
  q("history-storage-fill").style.width = percent + "%";
  q("history-storage-fill").classList.toggle("full",percent >= 90);
}
function setFilePreview(box, image) {
  if (typeof image !== "string" || !image.startsWith("data:image/png;base64,") || image.length > 350000) return;
  const img = document.createElement("img");
  img.alt = "";
  img.loading = "lazy";
  img.decoding = "async";
  img.src = image;
  box.replaceChildren(img);
}
function appendFilePreview(cell, entry, index) {
  const wrapper = document.createElement("div"), preview = document.createElement("div");
  wrapper.className = "history-file-cell";
  preview.className = "history-file-preview";
  preview.dataset.filePreview = String(index);
  preview.setAttribute("aria-hidden","true");
  preview.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3h7l5 5v13H7zM14 3v6h5M10 14h6M10 17h6"/></svg>';
  setFilePreview(preview,entry.preview);
  const description = document.createElement("div");
  description.className = "history-file-text";
  description.textContent = entry.name || t("Unknown file");
  appendFileDetails(description,entry.details);
  wrapper.append(preview,description);
  cell.append(wrapper);
  return description;
}
function appendFileDetails(cell, details) {
  if (!details || typeof details !== "object") return;
  const items = [];
  if (details.material) items.push(String(details.material));
  if (Number.isFinite(details.seconds)) {
    const mins = Math.round(details.seconds / 60);
    items.push(t("Estimated print time") + ": " + Math.floor(mins/60) + " " + t("h") + " " + (mins%60) + (russian ? " мин" : " min"));
  }
  if (Number.isFinite(details.layer_mm)) items.push(t("Layer height") + ": " + details.layer_mm + " mm");
  if ([details.x_mm, details.y_mm, details.z_mm].every(Number.isFinite))
    items.push(t("Dimensions") + ": " + [details.x_mm,details.y_mm,details.z_mm].map(v=>Number(v.toFixed(2))).join(" × ") + " mm");
  if (Number.isFinite(details.filament_mm)) items.push(t("Filament length") + ": " + (details.filament_mm/1000).toFixed(2) + (russian ? " м" : " m"));
  if (!items.length) return;
  const meta = document.createElement("div");
  meta.className = "history-file-details";
  for (const value of items) {
    const span = document.createElement("span");
    span.textContent = value;
    meta.append(span);
  }
  cell.append(meta);
}
function beginCloudUpload(input) {
  const file = input.files && input.files[0];
  input.value = "";
  if (!file || !app.auth || collectionBusy() || app.history.loading || app.historyMode !== "files") return;
  if (!/\.gcode(?:\.3mf)?$/i.test(file.name) || !file.size || file.size > 128*1024*1024) {
    app.fileDelete.notice = "Choose a non-empty G-code or sliced G-code.3MF file up to 128 MiB";
    renderHistory();
    return;
  }
  app.fileUpload = {file,pending:true};
  app.fileDelete.index = null;
  app.filePrint.index = null;
  app.fileDelete.notice = "Uploading file…";
  renderHistory();
  orca.postMessage({action:"upload_begin",request_id:app.history.request,name:file.name,size:file.size});
}
async function sendCloudUploadBlock(offset) {
  const session = app.fileUpload, request = app.history.request, file = session.file;
  if (!session.pending || !file || !Number.isSafeInteger(offset) || offset < 0 || offset > file.size) return;
  if (offset === file.size) {
    orca.postMessage({action:"upload_finish",request_id:request});
    return;
  }
  try {
    const bytes = new Uint8Array(await file.slice(offset,offset+192*1024).arrayBuffer());
    if (app.fileUpload !== session || request !== app.history.request || !app.auth) return;
    let binary = "";
    for (const byte of bytes) binary += String.fromCharCode(byte);
    orca.postMessage({action:"upload_chunk",request_id:request,offset,chunk:btoa(binary)});
  } catch (_) {
    if (app.fileUpload !== session) return;
    app.fileUpload = {file:null,pending:false};
    requestHistory(1);
    app.fileDelete.notice = "Cloud upload failed. Refresh the file list before retrying.";
    renderHistory();
  }
}
let cloudSourceSelection = 0, cloudSourceReceiver = null;
function newCloudPrintForm(index) {
  return {index,pending:false,printer:"",slot:"",sources:[],sourceState:"",confirmed:false,
          options:{bed_leveling:false,flow_calibration:false,timelapse:false}};
}
function appendCloudPrintControls(actions, entry, index) {
  if (!entry.can_print) return;
  const button = (label,fn) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = t(label);
    b.disabled = collectionBusy();
    if (label !== "Cancel" && label !== "Refresh material sources") b.className = "primary";
    b.onclick = fn;
    actions.append(b);
    return b;
  };
  if (app.filePrint.index !== index) {
    button("Print from cloud",()=>{
      app.filePrint=newCloudPrintForm(index);app.fileDelete.index=null;app.fileDelete.notice="";renderHistory();
    });
    return;
  }
  const form = app.filePrint;
  const printer = document.createElement("select"), source = document.createElement("select");
  printer.add(new Option(t("Select printer"),""));
  for (const p of app.printers.filter(p=>p.online && p.model === "Anycubic Kobra S1"))
    printer.add(new Option(p.name || p.model,String(p.id)));
  printer.value = form.printer;
  if (printer.value !== form.printer) {
    form.printer="";form.slot="";form.sources=[];form.sourceState="";form.confirmed=false;
  }
  printer.disabled = collectionBusy();
  source.add(new Option(t("Select material source"),""));
  const material = String(entry.details?.material || "").trim().toUpperCase();
  for (const tray of form.sources) {
    const actual = String(tray.material || "").trim();
    if (material && actual && material !== actual.toUpperCase()) continue;
    const label = (tray.slot === -1 ? t("External spool") : "ACE "+(tray.slot+1))
      + " · " + (actual || t("Material unknown"));
    source.add(new Option(label,String(tray.slot)));
  }
  source.value = form.slot;
  if (source.value !== form.slot) {form.slot="";form.confirmed=false;}
  if (!form.slot && source.options.length === 2) {
    source.selectedIndex=1;form.slot=source.value;form.confirmed=false;
  }
  source.disabled = collectionBusy() || source.options.length <= 1 || form.sourceState === "Checking material sources…";
  const sourceNotice = document.createElement("span");
  sourceNotice.className = "history-meta";
  sourceNotice.textContent = t(form.sourceState || (form.printer && source.options.length <= 1 ? "No compatible material source" : ""));
  function refreshSources() {
    if (collectionBusy()) return;
    const selection = ++cloudSourceSelection, request = app.history.request;
    form.printer = printer.value;
    form.sources=[];form.slot="";form.confirmed=false;
    form.sourceState = form.printer ? "Checking material sources…" : "";
    if (!form.printer) {renderHistory();return;}
    cloudSourceReceiver = d => {
      if (app.filePrint !== form || form.index !== index || d.sources_request !== request ||
          d.sources_selection !== selection || selection !== cloudSourceSelection ||
          Number(form.printer) !== d.sources_printer || app.history.request !== request) return;
      form.sources = !d.sources_error && Array.isArray(d.sources) ? d.sources : [];
      form.sourceState = d.sources_error || "";
      form.slot="";form.confirmed=false;
      renderHistory();
    };
    renderHistory();
    orca.postMessage({action:"print_sources",request_id:request,selection_id:selection,printer_id:Number(form.printer)});
  }
  printer.onchange = refreshSources;
  const opts = document.createElement("div"), heading = document.createElement("span");
  opts.className = "history-print-options";
  heading.textContent = t("Cloud print options");
  opts.append(heading);
  const label = document.createElement("label"), check = document.createElement("input");
  label.className = "history-print-confirm";
  check.type = "checkbox";
  check.checked = form.confirmed;
  check.disabled = collectionBusy() || source.disabled || !source.value;
  label.append(check,document.createTextNode(t("Confirm that this single-material G-code matches the selected Kobra S1, nozzle and loaded filament, and the bed is clear.")));
  actions.append(printer,source,sourceNotice);
  const refresh = button("Refresh material sources",refreshSources);
  refresh.disabled = collectionBusy() || !form.printer || form.sourceState === "Checking material sources…";
  actions.append(opts,label);
  const submit = button(app.filePrint.pending ? "Starting cloud print…" : "Confirm print",()=>{
    if (!app.auth || collectionBusy() || !form.printer || source.disabled || !form.slot || !form.confirmed) return;
    form.pending = true;
    app.fileDelete.notice = "Starting cloud print…";
    const printer_id = Number(form.printer), slot = Number(form.slot), options = {...form.options};
    renderHistory();
    orca.postMessage({action:"print_file",request_id:app.history.request,index,printer_id,slot,confirmed:true,options});
  });
  function syncConfirm() {
    check.disabled = collectionBusy() || source.disabled || !form.slot;
    check.checked = form.confirmed;
    submit.disabled = collectionBusy() || !form.printer || source.disabled || !form.slot || !form.confirmed;
  }
  source.onchange = ()=>{form.slot=source.value;form.confirmed=false;syncConfirm();};
  check.onchange = ()=>{form.confirmed=check.checked;syncConfirm();};
  for (const [key,title] of [["bed_leveling","Bed leveling before print"],["flow_calibration","Flow calibration before print"],["timelapse","Record timelapse"]]) {
    const option = document.createElement("label"), toggle = document.createElement("input");
    toggle.type="checkbox";toggle.checked=form.options[key];toggle.disabled=collectionBusy();
    toggle.onchange=()=>{form.options[key]=toggle.checked;form.confirmed=false;syncConfirm();};
    option.append(toggle,document.createTextNode(t(title)));opts.append(option);
  }
  syncConfirm();
  button("Cancel",()=>{app.filePrint={index:null,pending:false};renderHistory();});
}
function appendFileActions(cell, entry, index) {
  if (!entry.can_delete) return;
  const actions = document.createElement("div");
  actions.className = "history-file-actions";
  function button(label, fn, danger=false) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = t(label);
    b.disabled = collectionBusy();
    if (danger) b.className = label === "Delete permanently" || label === "Deleting…" ? "danger armed" : "danger";
    b.onclick = fn;
    actions.append(b);
  }
  if (app.fileDelete.index !== index) appendCloudPrintControls(actions, entry, index);
  if (app.fileDelete.index === index) {
    const warning = document.createElement("div");
    warning.className = "history-delete-warning";
    warning.textContent = t("Delete this file from Anycubic Cloud? This cannot be undone. Do not delete files used by active print jobs.");
    actions.append(warning);
    button(app.fileDelete.pending ? "Deleting…" : "Delete permanently", () => {
      if (!app.auth || collectionBusy() || app.historyMode !== "files") return;
      app.fileDelete.pending = true;
      app.fileDelete.notice = "";
      renderHistory();
      orca.postMessage({action:"delete_file",request_id:app.history.request,index,confirmed:true});
    }, true);
    button("Keep file", () => {app.fileDelete.index=null;renderHistory();});
  } else if (app.filePrint.index !== index) {
    button("Delete file", () => {app.fileDelete.index=index;app.filePrint.index=null;app.fileDelete.notice="";renderHistory();}, true);
  }
  cell.append(actions);
}
function renderHistory() {
  const h = app.history, files = app.historyMode === "files";
  q("history-modal").dataset.mode = files ? "files" : "history";
  renderCloudStorage(files);
  q("history-title").textContent = t(files ? "Cloud files" : "Print history");
  q("history-description").textContent = t(files ? (h.query ? "Search results across cloud pages. Check the file before printing." : "Cloud files in your Anycubic account. Use Search all cloud files to search beyond the current page.") : (h.query ? "Search results across print history pages. Filters apply to the results." : "Print jobs in your Anycubic Cloud account. Filters apply to the current page."));
  q("history-search-all").hidden = false;
  q("history-search-all").textContent = t(files ? "Search all cloud files" : "Search all print history");
  q("history-search-all").disabled = h.loading || collectionBusy() || !q("history-search").value.trim();
  q("history-page-label").hidden = !!h.query;
  q("history-search-exit").hidden = !h.query;
  q("history-search-exit").disabled = collectionBusy();
  q("history-search-exit").textContent = t(h.loading ? "Cancel search" : "Back to pages");
  q("history-column-2").textContent = t(files ? "Size" : "Printer");
  q("history-column-3").textContent = t(files ? "Uploaded" : "Created");
  q("history-column-4").textContent = t(files ? "Format" : "Status");
  q("history-printer-filter").style.display = files ? "none" : "";
  q("history-status-filter").style.display = files ? "none" : "";
  q("history-format-filter").style.display = files ? "" : "none";
  q("history-page").textContent = h.page;
  const draftQuery = q("history-search").value.trim();
  const changedQuery = h.query && draftQuery.toLowerCase() !== h.query.toLowerCase();
  q("history-notice").textContent = [
    h.query ? t("Active search") + ": " + h.query + "." : "",
    changedQuery ? t("Run a new search to look beyond these results.") : "",
    t(app.fileDelete.notice || ""),
    h.limited ? t("Search limit reached. Results may be incomplete. Use a more specific name or browse cloud pages.") : ""
  ].filter(Boolean).join(" ");
  q("cloud-upload-button").hidden = !files;
  q("cloud-upload-button").disabled = h.loading || collectionBusy() || h.error;
  q("history-refresh").disabled = h.loading || collectionBusy();
  q("history-prev").disabled = h.loading || collectionBusy() || h.page <= 1;
  q("history-next").disabled = h.loading || collectionBusy() || !!h.query || !h.hasMore;
  const printerOptions = new Map(app.printers.map(p => [String(p.id), String(p.name || p.id)]));
  for (const entry of h.entries) {
    if (entry.printer_id && !printerOptions.has(entry.printer_id))
      printerOptions.set(entry.printer_id, entry.printer || t("Printer") + " #" + entry.printer_id);
  }
  historyOptions(q("history-printer"), [...printerOptions], "All printers");
  historyOptions(q("history-state-filter"), ["Completed","Stopped","Printing","Paused","Unknown"].map(v=>[v,t(v)]), "All statuses");
  const formats = [...new Set(h.entries.map(e=>String(e.format || "").toLowerCase()).filter(Boolean))].sort();
  historyOptions(q("history-format"), formats.map(v=>[v,v.toUpperCase()]), "All formats");
  historyOptions(q("history-sort"), [["name",t("Name A–Z")],["newest",t("Newest first")],["oldest",t("Oldest first")], ...(files ? [["size",t("Largest first")]] : [])], "Cloud order");
  const search = q("history-search").value.trim().toLocaleLowerCase();
  const printerFilter = q("history-printer").value, statusFilter = q("history-state-filter").value;
  const entries = h.entries.filter(entry =>
    (!search || String(entry.name || "").toLocaleLowerCase().includes(search)) &&
    (files ? (!q("history-format").value || String(entry.format || "").toLowerCase() === q("history-format").value)
      : ((!printerFilter || entry.printer_id === printerFilter) && (!statusFilter || entry.state === statusFilter))));
  const sort = q("history-sort").value;
  if (sort === "name") entries.sort((a,b)=>String(a.name || "").localeCompare(String(b.name || ""),russian?"ru":"en",{numeric:true}));
  if (files && sort === "size") entries.sort((a,b)=>(b.size ?? -1)-(a.size ?? -1));
  if (sort === "newest" || sort === "oldest") entries.sort((a,b)=>{
    const x = historySortTime(a.created), y = historySortTime(b.created);
    if (x === null) return y === null ? 0 : 1;
    if (y === null) return -1;
    return sort === "newest" ? y-x : x-y;
  });
  q("history-clear").disabled = collectionBusy();
  q("history-count").textContent = h.loading || h.error ? "" : t("Shown") + ": " + entries.length + " / " + h.entries.length;
  const list = q("history-list");
  list.replaceChildren();
  if (h.loading || h.error || !entries.length) {
    const row = document.createElement("tr"), empty = document.createElement("td");
    empty.colSpan = 4;
    empty.className = "empty-box";
    empty.textContent = t(files ? (h.loading ? "Loading cloud files…" : h.error ? "Unable to load cloud files" : h.query ? "No matching files in cloud search" : h.entries.length ? "No matching files" : "No files on this page.") : (h.loading ? "Loading print history…" : h.error ? "Unable to load print history" : h.query ? "No matching jobs in history search" : h.entries.length ? "No matching jobs" : "No print jobs on this page."));
    row.append(empty);
    list.append(row);
    return;
  }
  for (const entry of entries) {
    const row = document.createElement("tr");
    const name = document.createElement("td");
    name.className = "history-name";
    if (files) {
      const index = h.entries.indexOf(entry);
      appendFileActions(appendFilePreview(name,entry,index),entry,index);
    } else {
      const description = appendFilePreview(name,entry,h.entries.indexOf(entry));
      if (entry.name && (entry.state === "Completed" || entry.state === "Stopped")) {
        const actions = document.createElement("div"), find = document.createElement("button");
        actions.className = "history-file-actions";
        find.type = "button";
        find.textContent = t("Find in cloud");
        find.disabled = collectionBusy();
        find.onclick = ()=>findHistoryFile(entry);
        actions.append(find);
        description.append(actions);
      }
    }
    const printer = document.createElement("td");
    printer.className = "history-meta";
    printer.textContent = files ? formatHistoryBytes(entry.size) : (entry.printer || (entry.printer_id ? t("Printer") + " #" + entry.printer_id : t("Unknown printer")));
    const date = document.createElement("td");
    date.className = "history-meta";
    date.textContent = historyDate(entry.created);
    const cell = document.createElement("td"), state = document.createElement("span");
    const status = ["Completed","Stopped","Printing","Paused"].includes(entry.state) ? entry.state : "Unknown";
    state.className = "history-state " + (files ? "" : status.toLowerCase());
    state.textContent = files ? (entry.format || "—") : t(status);
    cell.append(state);
    row.append(name,printer,date,cell);
    list.append(row);
  }
}
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && q("history-modal").classList.contains("open")) closeHistoryModal();
});

function showBanner(text, kind) {
  const el = q("banner");
  const txt = q("banner-text");
  if (app.bannerTimer) {
    clearTimeout(app.bannerTimer);
    app.bannerTimer = null;
  }
  if (!text) {
    el.className = "banner";
    txt.textContent = "";
    return;
  }
  txt.textContent = t(text);
  el.className = "banner visible " + (kind || "");
  app.bannerTimer = setTimeout(() => showBanner(""), kind === "error" ? 4500 : 3000);
}

function disarmCancel() {
  app.cancelArmed = false;
  if (app.cancelTimer) {
    clearTimeout(app.cancelTimer);
    app.cancelTimer = null;
  }
  const btn = q("btn-cancel");
  btn.classList.remove("armed");
  btn.textContent = t("Cancel print");
}

function handleCancel() {
  if (!app.cancelArmed) {
    app.cancelArmed = true;
    const btn = q("btn-cancel");
    btn.classList.add("armed");
    btn.textContent = t("Confirm cancellation");
    app.cancelTimer = setTimeout(disarmCancel, 4000);
    return;
  }
  disarmCancel();
  sendControl("cancel");
}

function sendControl(action) {
  if (!app.selected) return;
  const message = action === "cancel"
    ? (russian ? "Отмена печати…" : "Cancelling print…")
    : (russian ? "Отправка команды…" : "Sending " + action + " command...");
  showBanner(message, "");
  orca.postMessage({ action, device_id: app.selected });
}

function refreshPrinters() {
  showBanner("Refreshing printer list...", "");
  orca.postMessage({ action: "refresh" });
}

function selectPrinter(id) {
  stopCamera();
  app.selected = Number(id) || 0;
  resetDevice();
  renderPrinters();
  renderMaterials();
  orca.postMessage({ action: "select", id: app.selected });
}

let diagnosticsRequest = 0;
function clearDiagnostics() {
  diagnosticsRequest++;
  q("diagnostics-report").value="";
  q("diagnostics-copy").disabled=true;
  q("support-diagnostics").open=false;
}
function requestDiagnostics() {
  q("diagnostics-report").value=t("Loading diagnostics…");
  q("diagnostics-copy").disabled=true;
  orca.postMessage({action:"diagnostics",request_id:++diagnosticsRequest});
}
async function copyDiagnostics() {
  const report=q("diagnostics-report");
  if(q("diagnostics-copy").disabled)return;
  try {
    await navigator.clipboard.writeText(report.value);
    showBanner(t("Report copied"),"ok");
  } catch (_) {
    report.focus();report.select();
    showBanner(t("Select and copy the report"),"");
  }
}
function openDeviceDiagnostics() {
  openAccountModal();
  q("support-diagnostics").open=true;
  requestDiagnostics();
}
const panelControlIds={theme:"appearance-theme",density:"settings-density",motion:"settings-motion",
  cameraFit:"settings-camera-fit",cameraInfo:"settings-camera-info",chart:"settings-chart"};
function syncPanelSettings() {
  for(const [key,id] of Object.entries(panelControlIds)) q(id).value=panelPrefs[key];
  q("settings-language").value=russian?"ru":"en";
}
function setPanelPreference(key,value) {
  if(!Object.hasOwn(panelDefaults,key) || !panelChoices[key].includes(value)) return;
  panelPrefs[key]=value;
  document.documentElement.dataset["anysharik"+key[0].toUpperCase()+key.slice(1)]=value;
  q(panelControlIds[key]).value=value;
  try { localStorage.setItem("anysharik."+key,value); } catch (_) {}
  if(key==="chart") {
    TEMPERATURE_WINDOW_MS=Number(value)*60000;
    TEMPERATURE_SAMPLE_LIMIT=Number(value)*60+1;
    pruneTemperatures(Date.now());
  }
  scheduleTemperaturePlot();
}
function setPanelTheme(value) { setPanelPreference("theme",value); }
function resetPanelSettings() {
  for(const [key,value] of Object.entries(panelDefaults)) setPanelPreference(key,value);
  syncPanelSettings();
}
function openPanelSettings() {
  syncPanelSettings();
  q("panel-settings-modal").classList.add("open");
  q("appearance-theme").focus();
}
function closePanelSettings() {
  if (!q("panel-settings-modal").classList.contains("open")) return;
  q("panel-settings-modal").classList.remove("open");
  q("panel-settings-button").focus();
}
document.addEventListener("keydown", event => {
  if(event.key==="Escape" && q("panel-settings-modal").classList.contains("open")) closePanelSettings();
});
function openAccountModal() {
  clearDiagnostics();
  q("account-profile-status").textContent = t(app.auth ? "Connected" : "Not connected");
  q("account-profile-email").textContent = app.auth ? app.email || "Anycubic Cloud" : "Anycubic Cloud";
  q("account-modal").classList.add("open");
}

function closeAccountModal() {
  clearDiagnostics();
  q("account-modal").classList.remove("open");
}

function startBrowserLogin() {
  closeAccountModal();
  showBanner("Waiting for Anycubic sign-in...", "");
  orca.postMessage({ action: "login" });
}

function toggleDeviceMenu(ev) {
  ev.stopPropagation();
  q("device-menu").classList.toggle("open");
}

function closeDeviceMenu() {
  const menu = q("device-menu");
  if (menu) menu.classList.remove("open");
  const matMenu = q("mat-type-menu");
  if (matMenu) matMenu.classList.remove("open");
}

document.addEventListener("click", closeDeviceMenu);

function setDeviceSlide(index) {
  app.deviceSlide = index ? 1 : 0;
  q("device-slide-0").style.display = app.deviceSlide === 0 ? "grid" : "none";
  q("device-slide-1").style.display = app.deviceSlide === 1 ? "grid" : "none";
  q("device-dot-0").classList.toggle("active", app.deviceSlide === 0);
  q("device-dot-1").classList.toggle("active", app.deviceSlide === 1);
  q("device-slide-arrow").innerHTML = app.deviceSlide === 0 ? "&rsaquo;" : "&lsaquo;";
}

function copyDeviceCn() {
  const cn = q("info-id").textContent || "";
  if (!cn || cn === "-") return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(cn).then(() => showBanner("Copied CN: " + cn, "ok")).catch(() => {});
  } else {
    showBanner("CN: " + cn, "ok");
  }
}

function openDetailsModal() { q("details-modal").classList.add("open"); }
function closeDetailsModal() { q("details-modal").classList.remove("open"); }
function openFirmwareModal() { q("firmware-modal").classList.add("open"); }
function closeFirmwareModal() { q("firmware-modal").classList.remove("open"); }

const repeatWindowMs = 30000;
function clearRepeat() {
  app.repeat = null;
  clearInterval(app.repeatTimer);
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    clearRepeat();
    finishMove(false);
    updateMotion();
  }
});

function requestAxis(axis, direction) {
  const printer = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (app.axisPending || app.move || !printer || !printer.online || !app.motion || Date.now()-app.motionAt > 15000) return;
  const distance = direction * (app.step || 1);
  const command = direction ? axis + " " + (distance > 0 ? "+" : "") + distance + t(" mm") : t("Home ") + axis;
  const bed = axis === "Z" && direction ? t(direction > 0 ? "Lower bed" : "Raise bed") + " · " : "";
  q("move-title").textContent = printer.name + " · " + bed + command;
  app.move = {action:"axis", device_id:app.selected, axis, distance, confirmed:true};
  const repeat = app.repeat;
  if (repeat && repeat.device_id === app.selected && repeat.axis === axis &&
      repeat.distance === distance && performance.now() < repeat.until) {
    sendMove();
    return;
  }
  clearRepeat();
  q("repeat-info").textContent = !direction ? "" : russian
    ? "В течение 30 секунд этот же шаг в том же направлении выполняется без повторного подтверждения."
    : "For 30 seconds, the same step in this direction will run without another confirmation.";
  q("motion-modal").classList.add("open");
}

function finishMove(confirmed) {
  q("motion-modal").classList.remove("open");
  if (!confirmed || !app.move || !app.motion || app.selected !== app.move.device_id ||
      Date.now()-app.motionAt > 15000) {
    app.move = null;
    return;
  }
  if (app.move.distance) {
    app.repeat = {...app.move, until:performance.now()+repeatWindowMs};
    app.repeatTimer = setInterval(updateMotion, 1000);
  }
  sendMove();
}

function sendMove() {
  const move = app.move;
  app.move = null;
  app.axisPending = true;
  updateMotion();
  orca.postMessage(move);
}

function updateMotion() {
  const enabled = app.motion && Date.now()-app.motionAt <= 15000;
  q("card-axis").classList.toggle("motion-unavailable",!enabled);
  if (!enabled || (app.repeat && performance.now() >= app.repeat.until)) clearRepeat();
  document.querySelectorAll("#card-axis button").forEach(btn => btn.disabled = !enabled || app.axisPending);
  const chosen=app.printers.find(p=>Number(p.id)===Number(app.selected));
  const idle=["Idle","Ready"].includes(app.lastStatus?.state) && !(Number(app.lastStatus?.progress)>0);
  let note="Requires a connected, idle Kobra S1.";
  if(enabled) note="Home axes before moving. Check clearance.";
  else if(chosen?.online && chosen.model==="Anycubic Kobra S1"){
    if(!app.lastStatus || app.lastStatus.state==="Checking status") note="Waiting for motion status.";
    else if(!idle) note="Motion unavailable during an active job.";
    else if(app.motion && Date.now()-app.motionAt>15000) note="Motion status expired. Refresh the printer.";
    else note="Printer has not confirmed motion availability.";
  }
  q("motion-note").textContent = t(note);
  if (app.repeat) {
    const {axis, distance, until} = app.repeat;
    const seconds = Math.max(0, Math.ceil((until-performance.now())/1000));
    const step = axis + (distance > 0 ? "+" : "−") + " " + Math.abs(distance) + t(" mm");
    q("motion-note").textContent = step + (russian ? " без подтверждения · " + seconds + " с" : " without confirmation · " + seconds + " s");
  }
  if (!enabled && app.move) finishMove(false);
}

function setMaterialTab(btn, tab) {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  const hasAce = chosen ? chosen.has_ace !== false : true;
  if (tab === "spool" && hasAce) {
    showBanner("External spool holder is unavailable while ACE 1 is connected.", "error");
    return;
  }
  if (tab === "ace1" && !hasAce) {
    showBanner("ACE Pro is not connected to this printer.", "error");
    return;
  }
  btn.parentElement.querySelectorAll(".seg-tab").forEach(el => el.classList.remove("active"));
  btn.classList.add("active");
  app.matTab = tab || "ace1";
  renderMaterials();
}

// Preserve existing controls (including focus) when generated content is unchanged.
// Store the original markup, not innerHTML, because translation can edit text nodes.
const stableMarkup = new WeakMap();
function setStableMarkup(element, markup) {
  const previous = stableMarkup.get(element);
  if (previous && previous.markup === markup && previous.russian === russian) return;
  element.innerHTML = markup;
  stableMarkup.set(element, {markup, russian});
}
function safeSpoolColor(value) {
  return typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value) ? value.toUpperCase() : "#28302A";
}
function renderMaterials() {
  const tray = q("ace-tray");
  if (!tray) return;
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  const hasAce = chosen ? chosen.has_ace !== false : true;
  q("card-materials").classList.toggle("external", !hasAce);
  q("tab-spool").classList.toggle("locked", hasAce);
  q("tab-ace1").classList.toggle("locked", !hasAce);
  q("tab-spool").classList.toggle("active", !hasAce);
  q("tab-ace1").classList.toggle("active", hasAce);
  if (!hasAce) {
    const ext = app.externalSpool || { type: "Empty", color: "" };
    const empty = !ext.type || ext.type === "Empty";
    const color = safeSpoolColor(ext.color);
    const style = empty ? "" : `style="--spool-color:${color}"`;
    setStableMarkup(tray, `<button class="spool-slot" ${chosen?.online ? "" : "disabled"} onclick="openMaterialModal(-1)" title="External spool">
      <div class="spool-drum ${empty ? "empty" : ""}" ${style}></div>
      <span class="spool-type">${esc(empty ? t("Empty") : ext.type)}</span>
      <span class="external-label">${t("External spool")}</span>
    </button>`);
    q("drying-section").classList.remove("drying-active");
    q("drying-section").style.display = "none";
    q("ace-temp").textContent = "--";
    return;
  }
  q("drying-section").style.display = "grid";
  q("dry-switch").disabled = !(chosen && chosen.online);
  const aceTempText = app.drying.cur != null ? app.drying.cur + "°C" : "--";
  q("ace-temp").textContent = aceTempText;
  setStableMarkup(tray, app.slots.map((s, idx) => {
    const empty = !s.type || s.type === "Empty";
    const color = safeSpoolColor(s.color);
    const style = empty ? "" : `style="--spool-color:${color}"`;
    return `<button class="spool-slot ${empty ? "slot-empty" : ""}" ${chosen?.online ? "" : "disabled"} onclick="openMaterialModal(${idx})" title="Configure slot ${idx + 1}">
      <span class="spool-num">${idx + 1}</span>
      <div class="spool-drum ${empty ? "empty" : ""}" ${style}></div>
      <span class="spool-type">${esc(empty ? t("Empty") : s.type)}</span>
      <span class="slot-color" aria-hidden="true">${empty ? "" : `<span style="background:${color}"></span><span>${color}</span>`}</span>
    </button>`;
  }).join(""));
  q("drying-section").classList.toggle("drying-active", !!app.drying.on);
  q("dry-switch").classList.toggle("on", !!app.drying.on);
  q("dry-chip").textContent = aceTempText;
  q("dry-summary").style.display = app.drying.on ? "flex" : "none";
  q("dry-temp-label").textContent = aceTempText;
  q("dry-target-label").textContent = "/ " + app.drying.target + "°C";
  q("dry-time-label").textContent = app.drying.remain_min
    ? Math.floor(app.drying.remain_min / 60) + "h " + (app.drying.remain_min % 60) + "m"
    : app.drying.hours + "h";
}

function toggleMaterialMenu(ev) {
  ev.stopPropagation();
  q("mat-type-menu").classList.toggle("open");
}

function pickMaterialType(type) {
  app.draftType = type;
  q("mat-type-menu").classList.remove("open");
  renderMaterialTypeMenu();
  updateMaterialDraft();
}

function renderMaterialTypeMenu() {
  q("mat-type-label").textContent = app.draftType;
  q("mat-type-menu").innerHTML = MATERIAL_TYPES.map(t =>
    `<button type="button" class="select-opt ${t === app.draftType ? "active" : ""}" onclick="pickMaterialType('${t}')"><span style="width:14px;display:inline-block">${t === app.draftType ? "&#10003;" : ""}</span>${esc(t)}</button>`
  ).join("");
}

function openMaterialModal(idx) {
  app.editSlot = idx;
  const slot = (idx === -1 ? app.externalSpool : app.slots[idx]) || { type: "PETG", color: "#28302A" };
  app.draftType = slot.type || "PETG";
  app.draftColor = slot.color || "#28302A";
  renderMaterialTypeMenu();
  renderMaterialSwatches();
  updateMaterialDraft();
  q("material-modal").classList.add("open");
}

function closeMaterialModal() {
  q("mat-type-menu").classList.remove("open");
  q("material-modal").classList.remove("open");
}

function materialPalette(color) {
  const current = typeof color === "string" && /^#[0-9a-f]{6}$/i.test(color) ? color.toUpperCase() : "";
  return {current, colors: current && !SWATCHES.includes(current) ? [current,...SWATCHES] : [...SWATCHES]};
}
function renderMaterialSwatches() {
  const {current,colors} = materialPalette(app.draftColor);
  const grid = q("mat-swatches");
  grid.replaceChildren();
  for (const hex of colors) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "swatch";
    button.classList.toggle("active",hex === current);
    button.style.background = hex;
    button.title = hex;
    button.setAttribute("aria-label",hex);
    button.setAttribute("aria-pressed",String(hex === current));
    button.onclick = () => pickSwatch(hex);
    grid.append(button);
  }
}
function pickSwatch(hex) {
  app.draftColor = hex;
  renderMaterialSwatches();
  updateMaterialDraft();
}

function updateMaterialDraft() {
  const type = app.draftType || "Empty";
  const empty = type === "Empty";
  const drum = q("mat-preview-drum");
  drum.classList.toggle("empty", empty);
  drum.style.setProperty("--spool-color", safeSpoolColor(app.draftColor));
  q("mat-preview-type").textContent = type;
  q("mat-preview-hex").textContent = empty ? "-" : app.draftColor;
}

function saveMaterialSlot() {
  const type = app.draftType || "Empty";
  const color = type === "Empty" ? "" : app.draftColor;
  const next = { type, color };
  const idx = app.editSlot;
  if (idx === -1) {
    app.externalSpool = next;
    closeMaterialModal();
    renderMaterials();
    showBanner("Updated external spool preview (" + type + ").", "ok");
    return;
  }
  app.slots[idx] = next;
  closeMaterialModal();
  renderMaterials();
  orca.postMessage({
    device_id: app.selected,
    action: "set_ace_slot",
    slot_index: idx,
    material_type: type === "Empty" ? "" : type,
    color: color || "#FFFFFF",
  });
}

function feedFilament(act) {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!chosen || !chosen.online) return;
  if (act === "feed" && (app.editSlot == null || app.editSlot < 0)) {
    showBanner("Select an ACE Pro slot (1-4) to feed filament.", "error");
    return;
  }
  orca.postMessage({
    device_id: app.selected,
    action: "feed_filament",
    feed_action: act,
    slot_index: app.editSlot >= 0 ? app.editSlot : 0,
  });
}

function renderLight() {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  const pending = typeof app.lightPending === "boolean";
  const value = pending ? app.lightPending : app.lightOn;
  q("light-switch").disabled = !chosen?.online || pending;
  q("light-switch").classList.toggle("on", value === true);
  setText("light-state", !chosen?.online ? "—" : pending ? "…" :
    typeof value === "boolean" ? t(value ? "On" : "Off") : "—");
}
function clearLightPending() {
  clearTimeout(app.lightTimer);
  app.lightTimer = null;
  app.lightPending = null;
}
function toggleLight() {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!chosen || !chosen.online || typeof app.lightPending === "boolean") return;
  const nextOn = !app.lightOn;
  app.lightPending = nextOn;
  renderLight();
  app.lightTimer = setTimeout(() => {
    clearLightPending();
    app.lightOn = null;
    renderLight();
    showBanner(t("Light state not confirmed"), "error");
  },15000);
  orca.postMessage({ device_id: app.selected, action: "set_light", on: nextOn });
}

function setSpeedMode(mode) {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!chosen || !chosen.online) return;
  app.speedMode = mode;
  document.querySelectorAll("#speed-mode-group .step-btn").forEach(btn => {
    btn.classList.toggle("active", Number(btn.getAttribute("data-speed")) === Number(mode));
  });
  orca.postMessage({ device_id: app.selected, action: "set_print_settings", settings: { print_speed_mode: mode } });
}

function toggleDrying() {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!chosen || !chosen.online) return;
  const nextOn = !app.drying.on;
  const temp = Math.max(25, Math.min(60, Math.round(Number(app.drying.target) || 55)));
  const hours = Math.max(1, Math.min(24, Math.round(Number(app.drying.hours) || 8)));
  app.drying.on = nextOn;
  renderMaterials();
  orca.postMessage({
    device_id: app.selected,
    action: "set_drying",
    on: nextOn,
    target_temp: temp,
    duration_min: hours * 60,
  });
}

function openDryingModal() {
  q("dry-presets").innerHTML = DRY_PRESETS.map((p, idx) =>
    `<button class="preset-chip ${p.name === app.drying.preset ? "active" : ""}" onclick="selectDryPreset(${idx})">${esc(p.name)}</button>`
  ).join("");
  q("dry-modal-temp-input").value = String(Math.max(25, Math.min(60, Number(app.drying.target) || 55)));
  q("dry-modal-hours-input").value = String(Math.max(1, Math.min(24, Math.round(Number(app.drying.hours) || 8))));
  q("drying-modal").classList.add("open");
}

function closeDryingModal() { q("drying-modal").classList.remove("open"); }

function selectDryPreset(idx) {
  const p = DRY_PRESETS[idx];
  if (!p) return;
  app.drying.preset = p.name;
  app.drying.target = Math.max(25, Math.min(60, p.temp));
  app.drying.hours = p.hours;
  openDryingModal();
}

function saveDryingSettings() {
  const temp = Math.max(25, Math.min(60, Math.round(Number(q("dry-modal-temp-input").value) || 55)));
  const hours = Math.max(1, Math.min(24, Math.round(Number(q("dry-modal-hours-input").value) || 8)));
  app.drying.target = temp;
  app.drying.hours = hours;
  app.drying.on = true;
  closeDryingModal();
  renderMaterials();
  orca.postMessage({
    device_id: app.selected,
    action: "set_drying",
    on: true,
    target_temp: temp,
    duration_min: hours * 60,
  });
}

const controlFields = {
  nozzle:{id:"cm-nozzle",api:"target_nozzle_temp"},
  bed:{id:"cm-bed",api:"target_hotbed_temp"},
  fan_model:{id:"cm-fan-model",api:"fan_speed_pct"},
  fan_aux:{id:"cm-fan-aux",api:"aux_fan_speed_pct"},
  fan_exhaust:{id:"cm-fan-exhaust",api:"box_fan_level"}
};
function openControlModal() {
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!chosen || !chosen.online) return;
  const s = app.lastStatus || {};
  app.controlDraft = {device:app.selected, values:{}};
  for (const [key, field] of Object.entries(controlFields)) {
    const input = q(field.id);
    input.value = app.targets[key] ?? "";
    app.controlDraft.values[key] = input.value;
  }
  q("cm-chamber").value = app.targets.chamber ?? "";
  q("cm-chamber").disabled = true;
  q("cm-chamber").title = t("Chamber target is not supported by Cloud API.");
  q("cm-nozzle-hint").textContent = (s.nozzle != null ? "Now " + s.nozzle + "°C / " : "") + "Max 320°C";
  q("cm-bed-hint").textContent = (s.bed != null ? "Now " + s.bed + "°C / " : "") + "Max 120°C";
  q("control-modal").classList.add("open");
}

function closeControlModal() { app.controlDraft=null; q("control-modal").classList.remove("open"); }

function setText(id, value) {
  const el = q(id);
  if (el && el.textContent !== String(value)) el.textContent = value;
}

function showTarget(key, value) {
  setText("temp-" + key + "-target", Number(value) > 0 ? "/" + value + "°C" : "");
}

function applyTargetValue(key, val) {
  const limits = { nozzle: [0, 320], bed: [0, 120], chamber: [0, 65], fan_model: [0, 100], fan_aux: [0, 100], fan_exhaust: [0, 100] };
  const [lo, hi] = limits[key] || [0, 100];
  const num = Math.max(lo, Math.min(hi, Math.round(Number(val) || 0)));
  // Fan values are measurements; wait for telemetry instead of showing an
  // unconfirmed command as a measured speed.
  if (key.startsWith("fan_")) return num;
  app.targets[key] = num;
  if (key === "nozzle" || key === "bed") showTarget(key, num);
  else if (key === "chamber") setText("temp-chamber-target", "/" + num + "°C");
  return num;
}

function saveControlModal() {
  const draft = app.controlDraft;
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!draft || draft.device !== app.selected || !chosen?.online) {
    closeControlModal();
    return;
  }
  const settings = {};
  for (const [key, field] of Object.entries(controlFields)) {
    const input = q(field.id);
    if (input.value.trim() === "" || input.value === draft.values[key]) continue;
    if (!input.checkValidity() || !Number.isFinite(input.valueAsNumber)) {
      input.reportValidity();
      return;
    }
    settings[field.api] = Math.round(input.valueAsNumber);
  }
  closeControlModal();
  if (Object.keys(settings).length)
    orca.postMessage({device_id:app.selected, action:"set_print_settings", settings});
}

function editInlineControl(ev, key) {
  ev.stopPropagation();
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (!chosen || !chosen.online) return;
  const host = ev.currentTarget;
  if (host.querySelector("input")) return;
  const prevHtml = host.innerHTML;
  const unit = key.startsWith("fan_") ? "%" : "°C";
  const input = document.createElement("input");
  input.type = "number";
  input.className = "inline-num-input";
  input.value = app.targets[key] == null ? "" : String(app.targets[key]);
  const editingDevice = app.selected;
  const initialValue = input.value;
  const suffix = document.createElement("span");
  suffix.className = "metric-sub";
  suffix.textContent = unit;
  host.innerHTML = "";
  host.appendChild(input);
  host.appendChild(suffix);
  app.editingInline = true;
  input.focus();
  input.select();
  let done = false;
  function commit(save) {
    if (done) return;
    done = true;
    app.editingInline = false;
    const nextVal = input.value;
    host.innerHTML = prevHtml;
    if (save && editingDevice === app.selected && nextVal.trim() !== "" &&
        nextVal !== initialValue && Number.isFinite(Number(nextVal))) {
      const n = applyTargetValue(key, nextVal);
      const apiKeyMap = {
        nozzle: "target_nozzle_temp",
        bed: "target_hotbed_temp",
        fan_model: "fan_speed_pct",
        fan_aux: "aux_fan_speed_pct",
        fan_exhaust: "box_fan_level",
      };
      const apiKey = apiKeyMap[key];
      if (apiKey) {
        orca.postMessage({ device_id: app.selected, action: "set_print_settings", settings: { [apiKey]: n } });
      } else {
        showBanner("Chamber target is not supported by Cloud API.", "error");
      }
    }
  }
  input.addEventListener("click", e => e.stopPropagation());
  input.addEventListener("keydown", e => {
    if (e.key === "Enter") commit(true);
    else if (e.key === "Escape") commit(false);
  });
  input.addEventListener("blur", () => commit(true));
}

function setAxisStep(btn, step) {
  if (step !== (app.step || 1)) clearRepeat();
  app.step = step;
  updateMotion();
  btn.parentElement.querySelectorAll(".step-btn").forEach(el => el.classList.remove("active"));
  btn.classList.add("active");
}

function logoutAccount() {
  closeAccountModal();
  orca.postMessage({ action: "logout" });
}

function renderAuth() {
  const dot = q("auth-dot");
  dot.className = "dot " + (app.auth ? "online" : "offline");
  q("auth-label").textContent = app.auth ? (app.email || "Connected") : "Not connected";
  q("history-button").disabled = !app.auth;
  q("files-button").disabled = !app.auth;
}

function printerArt(model) {
  if (/photon/i.test(model)) return "#photon";
  if (/kobra[ -]*2/i.test(model)) return "#kobra-2";
  if (/kobra[ -]*3/i.test(model)) return "#kobra-3";
  if (/kobra/i.test(model) && !/kobra[ -]*s/i.test(model)) return "#open-frame";
  return "#printer-art";
}

function renderPrinters() {
  const list = q("printer-list");
  if (!app.printers.length) {
    setStableMarkup(list, app.auth
      ? '<div class="empty-box">No printers found in this account.</div>'
      : '<div class="empty-box">Connect your account to load printers.</div>');
  } else {
    setStableMarkup(list, app.printers.map(p => {
      const id = Number(p.id) || 0;
      const selected = id === Number(app.selected);
      const online = !!p.online;
      return `<button class="printer-item ${selected ? "selected" : ""} ${online ? "" : "is-offline"}" onclick="selectPrinter(${id})">
        <span class="printer-left">
          <span class="printer-icon"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg></span>
          <span class="printer-meta">
            <div class="printer-name">${esc(p.name || "Anycubic printer")}</div>
            <div class="printer-model">${esc(p.model || "Cloud device")}</div>
          </span>
        </span>
        <span class="pill"><span class="dot ${online ? "online" : "offline"}"></span>${t(online ? "Online" : "Offline")}</span>
      </button>`;
    }).join(""));
  }

  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  const art = printerArt(chosen?.model || "");
  document.querySelectorAll(".device-preview use").forEach(icon => icon.setAttribute("href", art));
  const hasPrinter = !!chosen;
  const isOnline = !!(chosen && chosen.online);
  q("quick-controls").disabled = !app.auth || !isOnline;
  if (!app.auth || !isOnline) q("ready-actions").hidden = true;
  if (!isOnline) {
    q("job-controls").style.display = "none";
  }
  // Job controls are governed by renderStatus, not unrelated page messages.
  if (!isOnline || !app.lastStatus) {
    q("btn-pause").disabled = true;
    q("btn-resume").disabled = true;
    q("btn-cancel").disabled = true;
  }

  document.querySelectorAll("#card-materials button").forEach(btn => {
    btn.disabled = !isOnline;
  });
  ["card-materials", "card-axis"].forEach(id => {
    const el = q(id);
    if (el) el.classList.toggle("is-offline", hasPrinter && !isOnline);
  });
  if (chosen) {
    q("printer-title").textContent = chosen.name || "Anycubic printer";
    q("printer-subtitle").textContent = chosen.model || "Anycubic Cloud printer";
    q("info-name").textContent = chosen.name || "-";
    q("info-model").textContent = chosen.model || "-";
    q("info-id").textContent = chosen.cn || chosen.id || "-";
    q("info-fw").textContent = chosen.firmware || "-";
    q("ace-name").textContent = chosen.ace_name || "ACE Pro";
    q("ace-fw").textContent = chosen.has_ace === false ? "Not connected" : (chosen.ace_firmware || "-");
    q("ace-status").textContent = chosen.has_ace === false ? "Not connected" : "Connected";
    q("ace-badge").className = "badge " + (chosen.has_ace === false ? "danger" : "ok");
    q("det-name").textContent = chosen.name || "-";
    q("det-cn").textContent = chosen.cn || chosen.id || "-";
    q("det-fw").textContent = chosen.firmware || "-";
    q("det-model").textContent = chosen.model || "-";
    q("det-mac").textContent = chosen.mac || "-";
    q("det-bind").textContent = chosen.bind_time || "-";
    q("det-time").textContent = chosen.print_time || "-";
    q("det-filament").textContent = chosen.filament || "-";
    q("det-count").textContent = chosen.print_count || "-";
    q("fw-printer-name").textContent = chosen.name || "-";
    q("fw-printer-model").textContent = chosen.model || "-";
    q("fw-printer-ver").textContent = chosen.firmware || "-";
    q("fw-ace-name").textContent = chosen.ace_name || "ACE Pro";
    q("fw-ace-ver").textContent = chosen.ace_firmware || "Not detected";
    q("info-online").textContent = t(isOnline ? "Online" : "Offline");
    q("info-online-badge").className = "badge " + (isOnline ? "ok" : "danger");
    q("info-online-dot").className = "dot " + (isOnline ? "online" : "offline");
    if (!isOnline) {
      q("mqtt-dot").className = "dot offline";
      q("mqtt-label").textContent = "Printer offline";
      q("info-telemetry").textContent = "Offline";
    }
  } else {
    q("printer-title").textContent = "No printer selected";
    q("printer-subtitle").textContent = app.auth
      ? "Select a printer from the sidebar"
      : "Connect your Anycubic Cloud account";
    ["info-name", "info-model", "info-id", "info-fw", "det-name", "det-cn", "det-fw", "det-model", "det-mac", "det-bind", "det-time", "det-filament", "det-count", "fw-printer-name", "fw-printer-model", "fw-printer-ver"].forEach(id => {
      q(id).textContent = "-";
    });
    q("ace-name").textContent = "ACE Pro";
    q("ace-fw").textContent = "-";
    q("fw-ace-name").textContent = "ACE Pro";
    q("fw-ace-ver").textContent = "-";
    q("info-online").textContent = "-";
    q("info-online-badge").className = "badge";
    q("info-online-dot").className = "dot";
  }
}

const FAN_KEYS = ["fan_model","fan_aux","fan_exhaust"];
const FAN_TTL_MS = 120000;
function receiveFanMeasurements(s) {
  const now = Date.now();
  for (const key of FAN_KEYS) {
    if (typeof s[key] !== "number" || !Number.isFinite(s[key])) {
      delete app.targets[key];
      delete app.fanAt[key];
      continue;
    }
    const age = s.fan_age_s?.[key];
    app.fanAt[key] = now - (Number.isFinite(age) ? Math.max(0,age)*1000 : 0);
    app.targets[key] = s[key];
  }
}
function updateFanDisplay() {
  const online = app.printers.some(p=>Number(p.id)===app.selected && p.online);
  const now = Date.now();
  for (const key of FAN_KEYS) {
    const id = key.slice(4), host = q("fan-"+id);
    const age = Math.max(0, now-(app.fanAt[key] ?? -Infinity));
    if (!online || age >= FAN_TTL_MS) {
      delete app.targets[key];
      delete app.fanAt[key];
    }
    if (host.querySelector("input")) continue;
    const valid = online && app.targets[key] != null;
    renderFanValue(id, valid ? app.targets[key] : null);
    host.dataset.stale = valid && age >= 60000 ? "true" : "false";
    host.title = valid
      ? (russian ? "Данные: " : "Data: ") + Math.floor(age/1000) + (russian ? " с назад" : " s ago")
      : (russian ? "Нет актуальных данных" : "No fresh data");
  }
}
function renderFanValue(id, value) {
  const valid = value != null && Number.isFinite(Number(value));
  const percent = valid ? Math.max(0,Math.min(100,Number(value))) : 0;
  setText("fan-"+id, valid ? percent+"%" : "—");
  q("bar-fan-"+id).style.width = percent+"%";
}
function tempRatio(cur, target) {
  if (cur == null) return 0;
  const max = target && target > 0 ? target : 100;
  return Math.max(0, Math.min(100, Math.round((Number(cur) / Number(max)) * 100)));
}

function renderStatus(s, isMqtt) {
  if (!s) return;
  app.lastStatus = s;
  if (s.nozzle_target != null) app.targets.nozzle = Number(s.nozzle_target) || 0;
  if (s.bed_target != null) app.targets.bed = Number(s.bed_target) || 0;
  if (s.chamber_target != null) app.targets.chamber = Number(s.chamber_target) || 0;
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  const isOnline = !!chosen?.online;
  const progress = Math.max(0, Math.min(100, Number(s.progress) || 0));
  const rawState = String(s.state || "Idle");
  const stateText = isOnline ? rawState : "Printer Offline";
  const lower = stateText.toLowerCase();
  const tone = !isOnline || lower.includes("offline") || lower.includes("err") || lower.includes("fail")
    ? "danger"
    : lower.includes("pause") || lower.includes("wait") || rawState === "Preparing"
      ? "warn"
      : lower.includes("print") || lower.includes("ready") || lower.includes("online")
        ? "ok"
        : "";
  const isPaused = isOnline && lower.includes("pause");
  const isPreparing = isOnline && rawState === "Preparing";
  const isPrinting = isOnline && !isPaused && !isPreparing &&
    (lower.includes("print") || lower.includes("heat") || lower.includes("run"));
  const isActiveJob = isPrinting || isPaused || isPreparing;
  const preview = q("job-preview");
  const image = isActiveJob && s.thumbnail;
  if (image && image.startsWith("data:image/png;base64,")) {
    if (preview.getAttribute("src") !== image) {
      preview.hidden = false;
      preview.src = image;
    }
  } else {
    preview.hidden = true;
    preview.removeAttribute("src");
  }
  q("job-controls").style.display = isActiveJob ? "grid" : "none";
  q("btn-pause").disabled = !isPrinting;
  q("btn-resume").disabled = !isPaused;
  q("btn-cancel").disabled = !isActiveJob;
  const ring = q("progress-ring");
  const ready = isOnline && !isActiveJob && !progress && ["idle","ready"].includes(lower);
  q("ready-actions").hidden = !(ready && app.auth);
  ring.style.setProperty("--p", isOnline ? progress : 0);
  ring.setAttribute("aria-valuenow",String(isOnline ? progress : 0));
  ring.setAttribute("aria-label",t("Print progress"));
  ring.parentElement.classList.toggle("ready", ready);
  ring.parentElement.classList.toggle("paused", isPaused);
  ring.parentElement.classList.toggle("offline", !isOnline);
  ring.parentElement.classList.toggle("active-job", isActiveJob);
  q("progress-text").textContent = isOnline && isActiveJob ? progress + "%" : "—";
  ring.hidden = false;
  ring.parentElement.closest(".card-job").dataset.state = !isOnline ? "offline" : ready ? "ready" : isPaused ? "paused" : isActiveJob ? "active" : "idle";
  q("job-state").textContent = t(stateText);
  q("job-badge").hidden = !isActiveJob && isOnline;
  q("job-badge").className = "badge " + tone;
  q("job-badge-dot").className = "dot " + (tone === "ok" ? "online" : tone === "danger" ? "offline" : tone);
  q("job-badge-text").textContent = t(isActiveJob ? "Active job" : "Disconnected");
  // An idle HTTP snapshot may still contain the last job name.
  // Never present that filename as the current job when no job is active.
  q("job-file").textContent = t(isOnline
    ? (ready ? "No active print" : (s.file || "No active print"))
    : "Printer is offline");
  const layers = isActiveJob && Number(s.total_layers)>0;
  const remaining = isActiveJob && s.remain_min != null && Number.isFinite(Number(s.remain_min)) && Number(s.remain_min)>0;
  q("job-details").hidden = !isActiveJob;
  setText("job-layers",layers ? (s.curr_layer != null ? s.curr_layer : "—") + "/" + s.total_layers : "—");
  const minutes = remaining ? Math.ceil(Number(s.remain_min)) : 0;
  const hours = Math.floor(minutes/60), mins = minutes%60;
  setText("job-remaining",remaining ? (hours ? hours+(russian?" ч ":"h ") : "")+mins+(russian?" мин":"m") : "—");
  setText("job-eta",remaining && !isPaused ? new Date(Date.now()+minutes*60000).toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"}) : "—");
  if (typeof s.light_on === "boolean" && typeof app.lightPending !== "boolean")
    app.lightOn = s.light_on;
  renderLight();
  if (s.speed_mode != null) {
    app.speedMode = Number(s.speed_mode);
    document.querySelectorAll("#speed-mode-group .step-btn").forEach(btn => {
      btn.classList.toggle("active", Number(btn.getAttribute("data-speed")) === app.speedMode);
    });
  }
  if (!app.editingInline) {
    setText("temp-nozzle", isOnline && s.nozzle != null ? s.nozzle + "°C" : "--°C");
    showTarget("nozzle", isOnline ? s.nozzle_target : null);
    q("bar-nozzle").style.width = isOnline ? tempRatio(s.nozzle, s.nozzle_target) + "%" : "0%";
    setText("temp-bed", isOnline && s.bed != null ? s.bed + "°C" : "--°C");
    showTarget("bed", isOnline ? s.bed_target : null);
    q("bar-bed").style.width = isOnline ? tempRatio(s.bed, s.bed_target) + "%" : "0%";
  }
  updateFanDisplay();
  if (Array.isArray(s.slots) && s.slots.length) {
    app.slots = s.slots;
  }
  if (s.drying && typeof s.drying === "object") {
    const mergedDry = Object.assign({}, app.drying, s.drying);
    if (s.drying.cur == null && app.drying.cur != null) mergedDry.cur = app.drying.cur;
    app.drying = mergedDry;
  }
  if (s.external_spool && typeof s.external_spool === "object") {
    app.externalSpool = s.external_spool;
  }
  renderMaterials();
  q("last-update").textContent = (russian ? "Обновлено " : "Updated ") + new Date().toLocaleTimeString();
  if (isOnline && isMqtt) {
    q("mqtt-dot").className = "dot online";
    q("mqtt-label").textContent = "MQTT live";
    q("info-telemetry").textContent = "MQTT live";
  } else if (isOnline) {
    q("mqtt-dot").className = "dot online";
    q("mqtt-label").textContent = "Cloud · HTTPS";
    q("info-telemetry").textContent = "Cloud · HTTPS";
  }
}

const samples = [];
let TEMPERATURE_WINDOW_MS = Number(panelPrefs.chart)*60000;
let TEMPERATURE_SAMPLE_LIMIT = Number(panelPrefs.chart)*60+1;
function recordTemperature(at, nozzle, bed) {
  const reading = value => typeof value === "number" && Number.isFinite(value) ? value : null;
  const sample = {at, nozzle:reading(nozzle), bed:reading(bed)};
  if (!Number.isFinite(at) || (sample.nozzle === null && sample.bed === null)) return;
  const last = samples[samples.length-1];
  // A wall-clock correction must not leave the history out of order.
  if (last && at < last.at) samples.length = 0;
  // Keep the latest reading in each fixed one-second bucket. Comparing with
  // the previous reading's age would erase history under continuous MQTT updates.
  if (last && !last.offline && samples.length && Math.floor(last.at/1000) === Math.floor(at/1000))
    samples[samples.length-1] = {at, nozzle:sample.nozzle ?? last.nozzle, bed:sample.bed ?? last.bed};
  else samples.push(sample);
  pruneTemperatures(at);
}
function markTemperatureOffline(at) {
  const last = samples[samples.length-1];
  if (!last || last.offline) return;
  if (at < last.at) samples.length = 0;
  else samples.push({at, nozzle:null, bed:null, offline:true});
  pruneTemperatures(at);
}
// HTTP reconciliation runs once per minute while MQTT is healthy.
// Bridge that interval plus three 5-second polling ticks, not longer outages.
const TEMPERATURE_LIVE_GAP_MS = 20000;
const TEMPERATURE_BRIDGE_MS = 75000;
function temperatureSegments(readings, key) {
  const segments = [];
  let segment = [];
  for (const sample of readings) {
    if (sample.offline) {
      segment = [];
      continue;
    }
    // Partial telemetry for the other sensor is not a disconnect.
    if (sample[key] == null) continue;
    const prev = segment[segment.length-1];
    if (!prev || sample.at-prev.at > TEMPERATURE_BRIDGE_MS) {
      segment = [];
      segments.push(segment);
    }
    segment.push(sample);
  }
  return segments;
}
function pruneTemperatures(now) {
  let first = 0;
  while (first < samples.length && samples[first].at < now-TEMPERATURE_WINDOW_MS) first++;
  first = Math.max(first, samples.length-TEMPERATURE_SAMPLE_LIMIT);
  if (first > 0) samples.splice(0,first);
}
let temperatureFrame = null;
function scheduleTemperaturePlot() {
  if (document.hidden || temperatureFrame !== null) return;
  temperatureFrame = requestAnimationFrame(() => {
    temperatureFrame = null;
    if (!document.hidden) plotTemperatures();
  });
}
const plot = q("plot"), sampleTip = q("sample-tip");
let plotScale, pointerX;
plot.addEventListener("pointerleave", () => { pointerX = null; sampleTip.hidden = true; });
plot.addEventListener("pointermove", event => {
  pointerX = event.clientX;
  showSample();
});
function showSample() {
  sampleTip.hidden = true;
  if (pointerX == null || !samples.length || !plotScale) return;
  const rect = plot.getBoundingClientRect();
  const x = (pointerX - rect.left) * plot.clientWidth / rect.width;
  const at = plotScale.from + (x - plotScale.left) / plotScale.width * TEMPERATURE_WINDOW_MS;
  const nearest = samples.reduce((a,b) => !a || Math.abs(b.at-at) < Math.abs(a.at-at) ? b : a, null);
  if (!nearest || nearest.offline || x < plotScale.left || Math.abs(nearest.at-at) > 10000) return;
  const temp = value => value == null ? "—" :
    Number(value).toLocaleString(russian ? "ru" : "en", {maximumFractionDigits:1}) + "°C";
  sampleTip.textContent = [
    new Date(nearest.at).toLocaleTimeString(),
    t("Nozzle") + "  " + temp(nearest.nozzle),
    t("Hotbed") + "  " + temp(nearest.bed)
  ].join("\n");
  sampleTip.hidden = false;
  const pos = plot.offsetLeft + x;
  const room = plot.offsetParent.clientWidth - sampleTip.offsetWidth - 8;
  sampleTip.style.left = Math.max(8, pos + 12 <= room ? pos + 12 : pos - sampleTip.offsetWidth - 12) + "px";
  sampleTip.style.top = Math.max(4, plot.offsetTop + (plot.clientHeight - sampleTip.offsetHeight) / 2) + "px";
}
function plotTemperatures() {
  const canvas = q("plot"), w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  const scale = window.devicePixelRatio || 1;
  const pixelWidth = Math.max(1,Math.round(w*scale)), pixelHeight = Math.max(1,Math.round(h*scale));
  if (canvas.width !== pixelWidth) canvas.width = pixelWidth;
  if (canvas.height !== pixelHeight) canvas.height = pixelHeight;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(pixelWidth/w,0,0,pixelHeight/h,0,0);
  ctx.clearRect(0,0,w,h);
  const now = Date.now(), from = now - TEMPERATURE_WINDOW_MS;
  const minutes=TEMPERATURE_WINDOW_MS/60000, unit=russian?" мин":" min";
  const fmt=value=>value.toLocaleString(russian?"ru":"en",{maximumFractionDigits:1})+unit;
  setText("chart-period",fmt(minutes));
  setText("chart-start","−"+fmt(minutes));
  setText("chart-middle","−"+fmt(minutes/2));
  pruneTemperatures(now);
  const max = Math.max(40, ...samples.map(s => Math.ceil(Math.max(s.nozzle||0,s.bed||0)/20)*20));
  const y = value => h-9-value/max*(h-18);
  const range = document.querySelector(".chart-range");
  const font = getComputedStyle(range);
  ctx.font = font.fontSize + " " + font.fontFamily;
  const left = Math.ceil(ctx.measureText("000°").width) + 8;
  range.style.paddingLeft = left + "px";
  plotScale = {from,left,width:w-left-6};
  showSample();
  ctx.fillStyle = getComputedStyle(q("connection-note")).color;
  for(let i=0;i<=4;i++){
    const value=i*max/4;
    ctx.fillText(value+"°",0,y(value)+4);
    ctx.globalAlpha=.22; ctx.fillRect(left,y(value),w-left-4,1); ctx.globalAlpha=1;
  }
  for(const key of ["nozzle","bed"]){
    const label = q("legend-"+key);
    const last = samples[samples.length-1]?.[key];
    label.textContent=t(key==="bed"?"Hotbed":"Nozzle")+"  "+(last==null?"—":last+"°C");
    ctx.fillStyle=ctx.strokeStyle=getComputedStyle(label).color;
    ctx.lineWidth=2;
    const color=getComputedStyle(label).getPropertyValue("--"+key).trim();
    const gradient=ctx.createLinearGradient(0,y(max),0,y(0));
    gradient.addColorStop(0,color+"2b");
    gradient.addColorStop(.8,color+"17");
    gradient.addColorStop(1,color+"00");
    // Use real sample times. Dashed links identify intervals without measurements;
    // never extend the trace into the future or across a known outage.
    let lastPoint = null;
    for (const segment of temperatureSegments(samples, key)) {
      const points = segment.map(sample => ({
        x:left+(sample.at-from)/TEMPERATURE_WINDOW_MS*plotScale.width,
        top:y(sample[key]), at:sample.at
      }));
      const first = points[0], last = points[points.length-1];
      ctx.beginPath();
      ctx.moveTo(first.x,first.top);
      for (const point of points.slice(1)) ctx.lineTo(point.x,point.top);
      ctx.lineTo(last.x,y(0));
      ctx.lineTo(first.x,y(0));
      ctx.save();
      ctx.fillStyle=gradient;
      ctx.fill();
      ctx.restore();
      // Stroke short intervals normally and mark interpolated ones as dashed.
      for (let i=1; i<points.length; i++) {
        const prev = points[i-1], point = points[i];
        ctx.setLineDash(point.at-prev.at > TEMPERATURE_LIVE_GAP_MS ? [4,3] : []);
        ctx.beginPath();
        ctx.moveTo(prev.x,prev.top);
        ctx.lineTo(point.x,point.top);
        ctx.stroke();
      }
      ctx.setLineDash([]);
      if (points.length === 1) {
        ctx.beginPath();
        ctx.arc(first.x,first.top,2,0,Math.PI*2);
        ctx.fill();
      }
      lastPoint=last;
    }
    if(lastPoint && !samples[samples.length-1]?.offline){
      ctx.beginPath();ctx.arc(lastPoint.x,lastPoint.top,4,0,Math.PI*2);ctx.fill();
    }
  }
}


function retryNote(deadline) {
  const seconds = Math.max(0, Math.ceil((deadline-Date.now())/1000));
  return seconds ? (russian ? "Повтор через " + seconds + " с" : "Retry in " + seconds + " s")
    : (russian ? "Повторное подключение…" : "Retrying…");
}
function showTransport(){
  const age = Math.max(0, Date.now() - (app.lastAt || 0));
  const stale = !app.lastAt || age >= 20000;
  const printer = app.printers.find(p=>Number(p.id)===app.selected);
  const detail = q("mqtt-detail");
  const connection = q("connection");
  const recovering = app.auth && app.refreshRetry;
  const pollRetry = app.auth && app.pollRetryAt > 0;
  const freshMqtt = !!(printer?.online && app.live && !stale);
  const warning = recovering || pollRetry || (!!printer?.online && stale);
  connection.dataset.tone = warning ? "warn" : "";
  let name;
  if (!freshMqtt && recovering) name = "Cloud reconnecting";
  else if (!freshMqtt && pollRetry) name = "Cloud status unavailable";
  else if (!printer || !printer.online) name = printer ? "Printer is offline" : "No printer selected";
  else name = !app.lastAt ? "Checking status" : stale ? "No fresh data" : app.live ? "MQTT live" : "Cloud · HTTPS";
  setText("connection", t(name));
  const reason = {
    handshake:"TLS handshake failed",handshake_no_cert:"TLS handshake failed. No client certificate configured",
    auth:"Broker rejected sign-in",no_cert:"Client certificate required",cert_load:"Cannot load certificate files",
    verify:"Server certificate verification failed",tls:"TLS unavailable",retry:"Reconnecting",
    subscribed:"Connected, awaiting data",off:"Disabled"
  };
  const notes = [];
  if (recovering || pollRetry) {
    if (freshMqtt) notes.push(t("Cloud status unavailable"));
    notes.push(retryNote(recovering ? app.refreshRetryAt : app.pollRetryAt));
  } else if (printer?.online) {
    notes.push(freshMqtt
      ? (russian ? "Сверка с облаком раз в минуту" : "Cloud sync every minute")
      : (russian ? "Опрос каждые 5 с" : "Polling every 5 s"));
  }
  if (app.lastAt && printer?.online) {
    const seconds = Math.floor(age/1000);
    const value = seconds >= 60
      ? Math.floor(seconds/60) + (russian ? " мин" : " min")
      : seconds + (russian ? " с" : " s");
    notes.push(russian ? "Данные: " + value + " назад" : "Data: " + value + " ago");
  }
  setText("connection-note", notes.join(" · "));
  detail.parentElement.hidden = !printer?.online || (freshMqtt && !warning);
  detail.textContent = "MQTT: " + t(reason[app.transport] || "Connecting");
  if (printer?.online && stale) {
    q("mqtt-label").textContent = q("info-telemetry").textContent = t(name);
    q("mqtt-dot").className = "dot warn";
  }
}

function resetDevice() {
  clearRepeat();
  app.axisPending = false;
  samples.length=0;
  app.motion=false;
  app.motionAt=0;
  app.lastAt=0;
  app.pollRetryAt=0;
  app.live=false;
  app.transport="off";
  clearLightPending();
  app.lightOn=null;
  app.speedMode=null;
  app.targets={};
  app.fanAt={};
  app.controlDraft=null;
  app.slots=[];
  app.externalSpool={type:"Empty",color:""};
  app.drying={on:false,cur:null,target:55,hours:8,preset:"PETG"};
  app.editingInline=false;
  document.querySelectorAll(".modal-backdrop.open").forEach(el=>el.classList.remove("open"));
  document.querySelectorAll("#speed-mode-group .step-btn").forEach(el=>el.classList.remove("active"));
  disarmCancel();
  renderStatus({state:"Checking status",file:"—"},false);
  app.lastStatus=null;
  q("last-update").textContent="—";
  updateMotion();
  plotTemperatures();
  showTransport();
}

function renderPluginUpdate(version) {
  const current = document.querySelector(".plugin-version").textContent.slice(1);
  const parse = value => typeof value === "string" && /^[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}$/.test(value) ? value.split(".").map(Number) : null;
  const latest = parse(version), installed = parse(current);
  let newer = false;
  if (latest && installed) {
    for (let i=0;i<3;i++) {
      if (latest[i] !== installed[i]) { newer = latest[i] > installed[i]; break; }
    }
  }
  document.querySelectorAll(".plugin-update").forEach(notice => {
    notice.hidden = !newer;
    notice.querySelector(".plugin-update-version").textContent = newer ? "v"+version : "";
    if (!newer) notice.open = false;
  });
}
function requestPluginUpdate() {
  orca.postMessage({action:"check_plugin_update"});
}
setInterval(requestPluginUpdate, 15 * 60 * 1000);

orca.onMessage(d => {
  if (!d || typeof d !== "object") return;
  if (Object.hasOwn(d,"plugin_latest_version")) {
    renderPluginUpdate(d.plugin_latest_version);
    return;
  }
  if (d.diagnostics_request !== undefined) {
    if (d.diagnostics_request === diagnosticsRequest &&
        q("account-modal").classList.contains("open") &&
        typeof d.diagnostics_report === "string") {
      q("diagnostics-report").value=d.diagnostics_report;
      q("diagnostics-copy").disabled=false;
    }
    return;
  }
  if (d.device_id && Number(d.device_id) !== Number(app.selected)) return;
  if (typeof d.light_report === "boolean") {
    app.lightOn = d.light_report;
    if (app.lightPending === d.light_report) clearLightPending();
    renderLight();
    return;
  }
  if (d.light_command_accepted === false) {
    clearLightPending();
    renderLight();
  }
  if (d.upload_request !== undefined) {
    if (!app.auth || app.historyMode !== "files" || d.upload_request !== app.history.request || !app.fileUpload.pending || !q("history-modal").classList.contains("open")) return;
    if (d.upload_done !== undefined) {
      app.fileUpload = {file:null,pending:false};
      if (d.upload_done) requestHistory(1);
      app.fileDelete.notice = d.upload_message || "Cloud upload failed. Refresh the file list before retrying.";
      renderHistory();
    } else if (Number.isFinite(d.upload_progress)) {
      q("history-notice").textContent = t("Uploading file…") + " " + d.upload_progress + "%";
    } else if (Number.isSafeInteger(d.upload_offset)) {
      q("history-notice").textContent = t("Preparing file…") + " " + Math.floor(100*d.upload_offset/app.fileUpload.file.size) + "%";
      sendCloudUploadBlock(d.upload_offset);
    }
    return;
  }
  if (d.sources_request !== undefined) {
    if (app.auth && app.historyMode === "files" && q("history-modal").classList.contains("open") && cloudSourceReceiver)
      cloudSourceReceiver(d);
    return;
  }
  if (d.file_print_request !== undefined) {
    if (!app.auth || app.historyMode !== "files" || d.file_print_request !== app.history.request || !app.filePrint.pending || !q("history-modal").classList.contains("open")) return;
    app.filePrint.pending = false;
    const entry = app.history.entries[app.filePrint.index];
    if (entry) {entry.can_print=false;entry.can_delete=false;}
    app.filePrint.index = null;
    if (d.file_print_ok) requestHistory(1);
    app.fileDelete.notice = d.file_print_message || "Check printer status before retrying.";
    renderHistory();
    if (!d.file_print_ok && d.file_print_message) q("history-notice").textContent += " " + t("Check printer status before retrying.");
    orca.postMessage({action:"poll_status"});
    return;
  }
  if (d.file_delete_request !== undefined) {
    if (!app.auth || app.historyMode !== "files" || d.file_delete_request !== app.history.request || !q("history-modal").classList.contains("open")) return;
    app.fileDelete.pending = false;
    const entry = app.history.entries[app.fileDelete.index];
    if (entry) entry.can_delete = false;
    app.fileDelete.index = null;
    if (d.file_delete_ok) requestHistory(1);
    app.fileDelete.notice = d.file_delete_message || "Deletion not confirmed. Refresh the list before trying again.";
    renderHistory();
    return;
  }
  if (d.file_preview_request !== undefined) {
    if (app.auth && d.file_preview_request === app.history.request && q("history-modal").classList.contains("open")
        && Number.isInteger(d.file_preview_index) && app.history.entries[d.file_preview_index]) {
      const entry = app.history.entries[d.file_preview_index];
      entry.preview = d.file_preview;
      const box = q("history-list").querySelector('[data-file-preview="' + d.file_preview_index + '"]');
      if (box) setFilePreview(box,entry.preview);
    }
    return;
  }
  if (d.storage_request !== undefined) {
    if (app.auth && app.historyMode === "files" && d.storage_request === app.history.request && q("history-modal").classList.contains("open")) {
      app.cloudStorage = d.cloud_storage || null;
      renderCloudStorage(true);
    }
    return;
  }
  if (d.history_request !== undefined) {
    if (!app.auth || d.history_request !== app.history.request || !q("history-modal").classList.contains("open")) return;
    app.history.loading = false;
    app.history.error = !!d.history_error;
    if (d.history) {
      app.history.entries = Array.isArray(d.history.entries) ? d.history.entries : [];
      app.history.hasMore = !!d.history.has_more;
      app.history.limited = !!d.history.search_limited;
    }
    renderHistory();
    return;
  }
  if (window.__anysharikAuthGate) window.__anysharikAuthGate(d);
  if (d.native_camera !== undefined && d.camera_session_id === cameraSid && cameraPc) {
    nativeCameraActive = d.native_camera === true;
    q("native-camera-button").disabled = false;
    q("native-camera-button").textContent = t(nativeCameraActive ? "Stop sharing snapshots" : "Share snapshots with Orca");
    q("native-camera-state").textContent = t(d.native_camera_message || (nativeCameraActive ? "Local snapshots enabled" : ""));
  }
  if (d.camera_error) {
    if (cameraSid && d.camera_session_id === cameraSid) {
      stopCamera();
      q("camera-state").textContent = t("Camera connection failed");
    }
    return;
  }
  if (d.camera_credentials && cameraSid && d.camera_session_id === cameraSid)
    startCamera(d.camera_credentials, d.device_id, d.camera_session_id);
  if (d.camera_answer && cameraSid && d.camera_session_id === cameraSid)
    finishCamera(d.camera_answer, d.camera_session_id);
  if (d.auth === false || (d.email !== undefined && app.email !== (d.email || ""))) closeHistoryModal();
  if (d.auth !== undefined) app.auth = !!d.auth;
  if (typeof d.refresh_retry === "boolean") {
    app.refreshRetry = d.refresh_retry;
    app.refreshRetryAt = d.refresh_retry ? Date.now() + (Number(d.retry_after_s)||0)*1000 : 0;
  }
  if (!app.auth) {
    app.refreshRetry = false;
    app.refreshRetryAt = app.pollRetryAt = 0;
  }
  if (d.email !== undefined) app.email = d.email || "";
  const changed = d.selected !== undefined && Number(d.selected) !== app.selected;
  if (d.selected !== undefined) app.selected = Number(d.selected) || 0;
  if (d.printers !== undefined) app.printers = Array.isArray(d.printers) ? d.printers : [];
  if (changed || d.auth === false) { stopCamera(); resetDevice(); }
  if (app.auth && Number.isFinite(d.poll_retry_after_s))
    app.pollRetryAt = d.poll_retry_after_s > 0 ? Date.now() + d.poll_retry_after_s*1000 : 0;
  const chosen = app.printers.find(p => Number(p.id) === Number(app.selected));
  if (chosen && d.online != null) chosen.online = d.online;
  if (chosen && d.has_ace != null) chosen.has_ace = d.has_ace;
  if (chosen?.online === false && (d.online != null || d.printers !== undefined)) {
    markTemperatureOffline(Date.now());
    scheduleTemperaturePlot();
  }
  renderAuth();
  renderPrinters();
  if (!d.status) renderMaterials();
  if (d.error || d.axis_sent) app.axisPending=false;
  if (d.error) app.motion=false;
  if (d.status) {
    app.lastAt=Date.now();
    app.live=!!d.mqtt;
    if (d.mqtt_state) app.transport=d.mqtt_state;
    if (d.motion !== undefined) {
      app.motion=d.motion;
      app.motionAt=app.lastAt;
    }
    if (!chosen?.online || !["Idle","Ready"].includes(d.status.state) || d.status.progress > 0) app.motion=false;
    if (chosen?.online && (d.status.nozzle!=null || d.status.bed!=null)) {
      recordTemperature(app.lastAt,d.status.nozzle,d.status.bed);
    }
    receiveFanMeasurements(d.status);
    renderStatus(d.status,app.live);
    scheduleTemperaturePlot();
    showTransport();
  }
  updateMotion();
  if (!d.status && d.mqtt === false && chosen && chosen.online) {
    q("mqtt-dot").className = "dot warn";
    q("mqtt-label").textContent = "MQTT connecting";
    q("info-telemetry").textContent = "Connecting";
  }
  showTransport();
  if (russian) translateLabels();
  if (d.message !== undefined) {
    showBanner(t(d.message), d.error ? "error" : "ok");
  }
});

let cameraPc=null,cameraSid=null,cameraDevice=null,cameraTimer=null,cameraSerial=0,cameraIceCancel=null;
let nativeCameraActive = false;
function toggleNativeCamera() {
  if (!cameraPc || !cameraSid || !app.auth || q("camera-video").hidden) return;
  const enabled = !nativeCameraActive;
  if (!enabled) nativeCameraActive = false;
  q("native-camera-button").disabled = true;
  orca.postMessage({action:"camera_native_toggle",device_id:app.selected,session_id:cameraSid,enabled});
}
function resetNativeCamera() {
  nativeCameraActive = false;
  q("native-camera-button").disabled = true;
  q("native-camera-button").textContent = t("Share snapshots with Orca");
  q("native-camera-state").textContent = "";
}
const nativeCameraCanvas = document.createElement("canvas");
setInterval(()=>{
  if (!nativeCameraActive || !cameraPc || !cameraSid || !app.auth) return;
  const video=q("camera-video");
  if (video.hidden || video.readyState < 2 || !video.videoWidth || !video.videoHeight) return;
  try {
    const scale=Math.min(1,320/video.videoWidth,240/video.videoHeight);
    nativeCameraCanvas.width=Math.max(1,Math.round(video.videoWidth*scale));
    nativeCameraCanvas.height=Math.max(1,Math.round(video.videoHeight*scale));
    nativeCameraCanvas.getContext("2d").drawImage(video,0,0,nativeCameraCanvas.width,nativeCameraCanvas.height);
    const frame=nativeCameraCanvas.toDataURL("image/jpeg",.65).split(",")[1];
    if (frame && frame.length <= 131072)
      orca.postMessage({action:"camera_native_frame",device_id:app.selected,session_id:cameraSid,frame});
  } catch (_) { /* A hidden or unavailable WebRTC frame is not shared. */ }
},1000);
function updateCameraFormat() {
  const video=q("camera-video"), label=q("camera-format");
  const visible=!!(cameraPc && cameraSid && !video.hidden && video.videoWidth && video.videoHeight);
  label.hidden=!visible;
  if(visible) label.textContent=video.videoWidth+" × "+video.videoHeight;
}
q("camera-video").addEventListener("resize",updateCameraFormat);
q("camera-video").addEventListener("playing", () => {
  if (!cameraPc || !cameraSid || q("camera-video").hidden) return;
  clearTimeout(cameraTimer);
  cameraTimer=null;
  q("camera-state").classList.add("live");
  q("camera-state").textContent = t("Live");
  updateCameraFormat();
  q("native-camera-button").disabled = false;
});
function toggleCamera(){
  if(cameraSid){stopCamera();return}
  if(!app.auth || !app.selected) return;
  cameraDevice=app.selected;
  cameraSid=String(cameraDevice)+"-"+Date.now()+"-"+(++cameraSerial);
  const sid=cameraSid;
  q("camera-video").parentElement.classList.add("connecting");
  q("camera-state").textContent=t("Connecting");
  q("camera-button").classList.add("stop");
  q("camera-button").textContent=q("camera-button").title=t("Stop camera");
  cameraTimer=setTimeout(()=>{
    if(cameraSid!==sid)return;
    stopCamera();
    q("camera-state").textContent=t("Camera connection timed out");
  },60000);
  orca.postMessage({action:"camera_open",device_id:cameraDevice,session_id:sid});
}
async function startCamera(credentials,deviceId,sid){
  if(cameraSid!==sid || cameraDevice!==Number(deviceId) || cameraPc) return;
  let pc;
  try{
    pc=new RTCPeerConnection({iceServers:[]});
    cameraPc=pc;
    const current=()=>cameraPc===pc && cameraSid===sid;
    pc.addTransceiver("video",{direction:"recvonly"});
    pc.ontrack=e=>{
      if(!current())return;
      q("camera-video").srcObject=e.streams[0] || new MediaStream([e.track]);
      q("camera-video").hidden=false;
    };
    pc.onconnectionstatechange=()=>{
      if(current() && pc.connectionState==="failed"){
        stopCamera();
        q("camera-state").textContent=t("Camera connection failed");
      }
    };
    const offer=await pc.createOffer();
    if(!current())return;
    await pc.setLocalDescription(offer);
    if(!current())return;
    await new Promise(resolve=>{
      const finish=()=>{
        pc.removeEventListener("icegatheringstatechange",check);
        clearTimeout(timer);
        if(cameraIceCancel===finish)cameraIceCancel=null;
        resolve();
      };
      const check=()=>{if(pc.iceGatheringState==="complete")finish()};
      const timer=setTimeout(finish,10000);
      cameraIceCancel=finish;
      pc.addEventListener("icegatheringstatechange",check);
      check();
    });
    if(!current())return;
    const sdp=pc.localDescription.sdp;
    const candidates=sdp.split("\r\n").filter(line=>line.startsWith("a=candidate:")).map(line=>line.slice(2));
    orca.postMessage({action:"camera_offer",device_id:deviceId,session_id:sid,credentials,sdp,candidates});
  }catch(e){
    if(cameraSid===sid){
      stopCamera();
      q("camera-state").textContent=t("Camera connection failed");
    }
  }
}
async function finishCamera(answer,sid){
  const pc=cameraPc;
  if(!pc || cameraSid!==sid)return;
  try{await pc.setRemoteDescription({type:"answer",sdp:answer})}
  catch(e){
    if(cameraPc===pc && cameraSid===sid){
      stopCamera();
      q("camera-state").textContent=t("Camera connection failed");
    }
  }
}
function stopCamera(){
  const pc=cameraPc, sid=cameraSid, device=cameraDevice;
  cameraPc=null; cameraSid=null; cameraDevice=null;
  clearTimeout(cameraTimer); cameraTimer=null;
  if(cameraIceCancel)cameraIceCancel();
  resetNativeCamera();
  const video=q("camera-video");
  q("camera-state").classList.remove("live");
  video.parentElement.classList.remove("connecting");
  if(pc){
    pc.ontrack=null; pc.onconnectionstatechange=null;
    for(const receiver of pc.getReceivers()) receiver.track?.stop();
    pc.close();
  }
  video.srcObject=null; video.hidden=true;
  updateCameraFormat();
  q("camera-button").classList.remove("stop");
  q("camera-button").textContent=q("camera-button").title=t("Start camera");
  q("camera-state").textContent=t("Camera stopped");
  if(sid)orca.postMessage({action:"camera_close",device_id:device,session_id:sid});
}
function toggleCameraFullscreen(){const stage=q("camera-video").parentElement;if(document.fullscreenElement)document.exitFullscreen();else stage.requestFullscreen?.()}
window.addEventListener("beforeunload",stopCamera);
window.addEventListener("pagehide",stopCamera);

// Preserve readable control sizes; the layout scrolls when space is limited.
const plotObserver = new ResizeObserver(scheduleTemperaturePlot);
plotObserver.observe(q("plot"));
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (temperatureFrame !== null) cancelAnimationFrame(temperatureFrame);
    temperatureFrame = null;
    sampleTip.hidden = true;
  } else scheduleTemperaturePlot();
});

function requestBackgroundStatus() {
  if (!app.auth) return;
  if (app.refreshRetry) {
    orca.postMessage({action:"refresh", automatic:true});
  } else if (app.selected) {
    orca.postMessage({action:"poll_status"});
  }
}
setInterval(() => {
  if (app.auth && app.selected) {
    pruneTemperatures(Date.now());
    scheduleTemperaturePlot();
    updateMotion();
  }
  if (app.auth) {
    showTransport();
    updateFanDisplay();
  }
  requestBackgroundStatus();
}, 5000);
</script>
<div id="auth-gate" style="position:fixed;inset:0;background:radial-gradient(ellipse at top,var(--accent-soft),transparent 65%),var(--bg);display:grid;place-items:center;z-index:1000">
  <div style="width:min(420px,calc(100vw - 40px));background:var(--surface);border:1px solid var(--border);border-radius:18px;box-shadow:0 24px 60px #0004;padding:32px;text-align:center">
    <div class="auth-plugin-version">AnySharik <span class="plugin-version">v__ANYSHARIK_VERSION__</span></div>
    <details class="plugin-update" hidden><summary><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V3m-5 5 5-5 5 5M4 16v4h16v-4"/></svg><span>Update available</span><span class="plugin-update-version"></span></summary><p>Update AnySharik through File → Plugins in OrcaSlicer.</p></details>
    <h2 style="margin:0 0 12px;font-size:17px">Sign in to Anycubic Cloud</h2>
    <p id="auth-gate-text" style="color:var(--muted);line-height:1.5;margin:0 0 20px">Sign in is required before you can use printer controls.</p>
    <button id="auth-gate-button" class="primary">Sign in</button>
  </div>
</div>
<script>
(function(){
  const gate=document.getElementById("auth-gate"),button=document.getElementById("auth-gate-button"),text=document.getElementById("auth-gate-text");
  function show(error){gate.style.display="grid";button.disabled=false;text.textContent=t(error||"Sign in is required before you can use printer controls.")}
  button.onclick=function(){button.disabled=true;text.textContent=t("Waiting for the official Anycubic sign-in window...");orca.postMessage({action:"login"})};
  window.__anysharikAuthGate=function(data){if(data.auth===true){gate.style.display="none"}else if(data.auth===false){show(data.message||data.error)}};
  show();
  translateLabels();
  updateMotion();
  orca.postMessage({action:"load"});
  requestPluginUpdate();
})();
</script>
</body>
</html>""".replace("__ANYSHARIK_VERSION__", PLUGIN_VERSION)
