const byId = (id) => document.getElementById(id);
const api = (u, m = "GET") => fetch(u, { method: m }).then((r) => r.json());
const toggle = byId("toggle"), pill = byId("pill"), feed = byId("feed");
const seen = new Set(); let rtm = 0, rec = 0, oth = 0;
function setPill(label, ok) {
  pill.textContent = label;
  pill.className = ok ? "pill ok" : "pill off";
  toggle.textContent = ok ? "Simulate Disconnect" : "Reconnect";
}
function renderEvent(ev, recovered, grp = "port-RTM") {
  if (grp && grp !== "port-RTM") { byId("oth").textContent = ++oth; return; }
  if (seen.has(ev.seq)) return;
  seen.add(ev.seq); byId("rtm").textContent = ++rtm;
  if (recovered) byId("rec").textContent = ++rec;
  const li = document.createElement("li"), tag = document.createElement("span");
  tag.className = recovered ? "tag rec" : "tag live";
  tag.textContent = recovered ? "RECOVERED" : "LIVE";
  const txt = ` #${ev.seq} · ${ev.manifest} · ${ev.stage}: ${ev.detail}`;
  li.append(tag, `${txt} (${ev.status})`); feed.appendChild(li);
}
function renderAll(list, r) { list.forEach((e) => renderEvent(e, r)); }
