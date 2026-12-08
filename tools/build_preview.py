"""يبني preview.html: صفحة واحدة مستقلة للمكتب ثلاثي الأبعاد تعمل بلا خادم (محاكاة داخل المتصفح)."""
import ast, base64, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
dash = root / "dashboard"
THREE = "0.160.0"

app = (root / "api" / "app.py").read_text()
def literal(name):
    m = re.search(rf"^{name} = (\[.*?^\])", app, re.S | re.M)
    return ast.literal_eval(m.group(1))

css = (dash / "3d.css").read_text()
html = (dash / "3d.html").read_text()
world = (dash / "office-world.js").read_text()
main = (dash / "3d.js").read_text()

world = world.replace("import * as THREE from 'three';", "").replace("export { OFFICE };", "").replace("export const OFFICE", "const OFFICE").replace("export function", "function")
main = main.replace("import { buildOffice, OFFICE } from './office-world.js';", "")
glb = base64.b64encode((dash / "assets" / "employee-rigged.glb").read_bytes()).decode()
old = re.search(r"loader\.load\('/dashboard/assets/employee-rigged\.glb', \(gltf\) => \{(.*?)\}, undefined, \(\) => \{", main, re.S)
assert old, "loader pattern not found"
main = main.replace(old.group(0), "const __glb = Uint8Array.from(atob('" + glb + "'), (c) => c.charCodeAt(0)).buffer;\nloader.parse(__glb, '', (gltf) => {" + old.group(1) + "}, () => {")
main = main.replace("/dashboard/assets/ceo-profile.png", "")

shim = (root / "tools" / "preview_shim.js").read_text()
shim = shim.replace("__EMPLOYEES__", json.dumps(literal("EMPLOYEES"), ensure_ascii=False)).replace("__DEPARTMENTS__", json.dumps(literal("DEPARTMENTS"), ensure_ascii=False))

imap = {"imports": {
    "three": f"https://cdn.jsdelivr.net/npm/three@{THREE}/build/three.module.js",
    "three/addons/": f"https://cdn.jsdelivr.net/npm/three@{THREE}/examples/jsm/"}}
html = re.sub(r'<link rel="stylesheet" href="/dashboard/3d.css" />', lambda m: f"<style>{css}</style>", html)
html = re.sub(r'<link rel="icon"[^>]*>', "", html)
html = re.sub(r'<script type="importmap">.*?</script>\s*<script type="module" src="/dashboard/3d.js"></script>',
              lambda m: f'<script>{shim}</script>\n<script type="importmap">{json.dumps(imap)}</script>\n<script type="module">\n{world}\n{main}\n</script>', html, flags=re.S)
assert "<script type=\"module\">" in html
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else root / "preview.html")
out.write_text(html)
print(out, round(out.stat().st_size / 1e6, 2), "MB")
