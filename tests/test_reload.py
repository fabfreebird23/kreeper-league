"""A push replaces kreeper/ under a running server. Every visitor's first load
must get the new modules, however many arrive at once."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = '''
import pathlib, sys, threading
src = pathlib.Path("app.py").read_text()
head = src[src.index("def _fresh_kreeper()"):src.index("st.set_page_config(")]
code = compile(head, str(pathlib.Path("app.py").resolve()), "exec")
bad = []
def visit():
    ns = {"__file__": str(pathlib.Path("app.py").resolve()), "sys": sys, "threading": threading}
    try:
        exec(code, ns)
        assert ns["theme"].CSS
    except BaseException as e:
        bad.append(repr(e))
sys.setswitchinterval(1e-6)
for deploy in range(6):
    if deploy:
        sys.modules["kreeper"]._fingerprint = "an older deploy"
        old = sys.modules["kreeper.theme"]
    ts = [threading.Thread(target=visit) for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not deploy or sys.modules["kreeper.theme"] is not old, "kept the old modules"
assert not bad, bad
'''


def test_first_loads_after_a_deploy_do_not_trip_over_each_other():
    r = subprocess.run([sys.executable, "-c", RUN], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-1500:]
