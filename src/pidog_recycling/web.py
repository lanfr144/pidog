"""The web page (spec section 9): live picture, last decision with its percentage, head drawn from the actuator state, reset button
(and the Esc key), log table with a drop-down for the right answer. No password: school network only. Flask."""
from __future__ import annotations

import io
import threading

from flask import Flask, abort, jsonify, request, send_file

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>PiDog Recycling Helper</title>
<style>
body{font-family:system-ui,sans-serif;margin:1rem auto;max-width:1000px;padding:0 1rem;color:#222}
.top{display:flex;gap:1.2rem;flex-wrap:wrap}.card{border:1px solid #ccc;border-radius:8px;padding:.8rem;flex:1;min-width:280px}
img.view{width:100%;border-radius:6px;background:#eee;min-height:120px}button{padding:.5rem 1rem;margin:.2rem;font-size:1rem}
#big{font-size:1.8rem;font-weight:600}table{border-collapse:collapse;width:100%;font-size:.9rem}td,th{border-bottom:1px solid #ddd;padding:.3rem;text-align:left}
td img{height:48px;border-radius:4px}.chip{display:inline-block;width:.9rem;height:.9rem;border-radius:50%;border:1px solid #888;vertical-align:middle}
</style><h1>PiDog Recycling Helper</h1>
<div class="top">
<div class="card"><img class="view" id="frame" alt="camera"><div><button id="run">Look at the object</button>
<label><input type="checkbox" id="auto"> auto (every 6 s)</label> <button id="reset">Back to start position (Esc)</button>
<button id="restart">Clear the log and start again</button></div></div>
<div class="card"><div id="big">-</div><div id="detail"></div><div id="said" style="color:#555"></div>
<svg id="head" width="220" height="120" viewBox="-110 -60 220 120"><line x1="-100" y1="45" x2="100" y2="45" stroke="#999"/>
<g id="bins"></g><g id="neck"><circle r="26" fill="#c9a37a" stroke="#555"/><circle cx="9" cy="-6" r="3"/><circle cx="-9" cy="-6" r="3"/>
<path d="M-8 10 Q0 16 8 10" fill="none" stroke="#555"/></g></svg></div></div>
<h2>Log</h2><table><thead><tr><th>Photo</th><th>Time</th><th>Dog</th><th>AI answer</th><th>Decision</th><th>Right answer</th></tr></thead><tbody id="log"></tbody></table>
<script>
const $=id=>document.getElementById(id);let LABELS=[];
async function j(url,opt){const r=await fetch(url,opt);return r.json()}
function post(url,body){return j(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})})}
function drawHead(s,bins){$('neck').setAttribute('transform',`translate(${s.yaw*2.2},0) rotate(${s.roll})`);
$('bins').innerHTML=(bins||[]).map(b=>`<rect x="${b.yaw*2.2-14}" y="20" width="28" height="25" fill="${b.hex}" stroke="#555"/>`).join('')}
function show(st){const l=st.last||{};let t='-';
if(l.state==='start')t='-';else if(l.state==='aucun')t='no object';else if(l.state==='no_image')t='no picture';
else if(l.state==='decision')t=`${l.bin_name} (${l.predicted} ${(l.p*100).toFixed(0)} %)`;
else if(l.state==='inconnu')t=l.predicted?`not sure (${l.predicted} ${(l.p*100).toFixed(0)} %)`:'not sure (object not centred)';
$('big').textContent=t;$('detail').textContent=l.note||'';$('said').textContent=st.head.said?'says: '+st.head.said:'';
drawHead(st.head,st.bins);LABELS=st.labels}
async function refresh(){show(await j('/api/state'));$('frame').src='/frame.jpg?'+Date.now();loadLog()}
async function loadLog(){const rows=await j('/api/log');$('log').innerHTML=rows.map(e=>{const opts=['',...LABELS,'rien'].map(o=>`<option ${o===(e.human_label||'')?'selected':''}>${o}</option>`).join('');
return `<tr><td><img src="/photo/${e.id}.jpg"></td><td>${e.time.replace('T',' ')}</td><td>${e.dog} (${e.mode})</td><td>${e.predicted||'-'} ${e.predicted?(100*(e.probs[e.predicted]||0)).toFixed(0)+' %':''}</td><td>${e.decision}</td><td><select data-id="${e.id}">${opts}</select></td></tr>`}).join('');
document.querySelectorAll('select[data-id]').forEach(s=>s.onchange=async()=>{if(s.value){await post('/api/correct',{id:s.dataset.id,label:s.value});loadLog()}})}
$('run').onclick=async()=>{$('run').disabled=true;try{await post('/api/run')}finally{$('run').disabled=false}refresh()};
$('restart').onclick=async()=>{if(!confirm('Move the log to logs/archive/ and start again from the first picture?'))return;
const r=await post('/api/restart');if(r.error){alert(r.error);return}$('auto').checked=false;refresh()};
$('frame').onerror=()=>{$('frame').style.visibility='hidden'};$('frame').onload=()=>{$('frame').style.visibility='visible'};
$('reset').onclick=async()=>{await post('/api/reset');refresh()};
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('reset').click()});
setInterval(()=>{if($('auto').checked)$('run').click()},6000);refresh();
</script></html>"""


def create_app(pipeline, store, settings):
    app = Flask(__name__)
    app.config["JSON_AS_ASCII"] = False
    busy = threading.Lock()

    def bins():
        return [{"colour": b.colour, "hex": b.hex, "yaw": b.yaw} for b in settings.bins]

    def last_json():
        r = pipeline.last
        out = {"state": r.state, "note": r.note, "moves": r.moves, "predicted": None, "p": None, "bin": None, "bin_name": None}
        if r.decision is not None:
            out.update(predicted=r.decision.predicted, p=round(r.decision.p, 4), decision=r.decision.decision)
            if r.decision.bin is not None:
                out.update(bin=r.decision.bin.colour, bin_name=r.decision.bin.speech("en"))
        elif r.entry:
            out["entry"] = r.entry["id"]
        return out

    @app.get("/")
    def index():
        return PAGE

    @app.get("/api/state")
    def state():
        return jsonify({"last": last_json(), "head": pipeline.actuator.state, "bins": bins(), "labels": store.labels,
                        "camera": settings.camera, "gesture": settings.gesture})

    @app.post("/api/run")
    def run():
        if not busy.acquire(blocking=False):
            return jsonify({"error": "a round is already running"}), 409
        try:
            pipeline.run_once()
        finally:
            busy.release()
        return jsonify(last_json())

    @app.post("/api/reset")
    def reset():
        pipeline.reset()
        return jsonify({"ok": True, "head": pipeline.actuator.state})

    @app.post("/api/restart")
    def restart():
        if not busy.acquire(blocking=False):
            return jsonify({"error": "a round is running, try again in a moment"}), 409
        try:
            pipeline.restart()
            archived = store.archive()
        finally:
            busy.release()
        return jsonify({"ok": True, "archived": archived})

    @app.get("/api/log")
    def log():
        return jsonify(store.newest_first())

    @app.post("/api/correct")
    def correct():
        data = request.get_json(silent=True) or {}
        try:
            return jsonify(store.correct(str(data.get("id", "")), str(data.get("label", ""))))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.get("/photo/<name>.jpg")
    def photo(name):
        try:
            return send_file(store.photo_path(name), mimetype="image/jpeg")
        except ValueError:
            abort(404)

    @app.get("/frame.jpg")
    def frame():
        img = pipeline.last_image
        if getattr(pipeline.camera, "live", False) and pipeline.lock.acquire(blocking=False):
            try:
                img = pipeline.camera.grab() or img
            finally:
                pipeline.lock.release()
        if img is None:
            abort(404)
        buf = io.BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=80)
        buf.seek(0)
        return send_file(buf, mimetype="image/jpeg")

    return app
