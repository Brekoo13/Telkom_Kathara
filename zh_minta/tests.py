"""A Kathará zárthelyi indítása és ellenőrzése (Telekommunikációs Hálózatok).

Kell hozzá: a Docker Desktop (fusson!) és a Kathará. A parancsokat ebben a mappában add ki (ahol a tests.py van).
<KÓD>: a feladat Moodle kérdésében szereplő kód, pontosan másold ki.

  python tests.py start            elindítja a hálózatot (az első alkalommal elkészíti a telkom_labor
                                   Docker-képet, ez eltarthat néhány percig)
  python tests.py check <KÓD>      rögzíti az eszközök jelenlegi állapotát, értékeli a megoldásodat, és
                                   kiírja a kódokat a Moodle kvízhez; bármikor futtathatod, akár többször is
  python tests.py stop             leállítja a hálózatot (a munkád a lab/shared mappában megmarad)

Belépés egy eszközbe (egy MÁSIK ablakban, a lab mappában):
  kathara connect <eszköz>         vagy Windowson: .\\connect.bat <eszköz>
"""

import os
import shutil
import subprocess
import sys
import threading

HELP_EN = """Starting and checking the Kathará midterm (Telecommunication Networks).

You need Docker Desktop (running!) and Kathará. Run the commands in this folder (where tests.py is).
<CODE>: the code in the task's Moodle question; copy it exactly.

  python tests.py start            starts the network (the first time it builds the telkom_labor Docker image,
                                   which can take a few minutes)
  python tests.py check <CODE>     records the devices' current state, grades your solution, and prints the
                                   codes for the Moodle quiz; run it any time, as often as you like
  python tests.py stop             stops the network (your work stays in the lab/shared folder)

Entering a device (in ANOTHER window, in the lab folder):
  kathara connect <device>         or on Windows: .\\connect.bat <device>
"""

IMAGE = "python:3.12-slim"       # the obfuscated tests only run with exactly this Python version
LAB_IMAGE = "telkom_labor"       # the devices' image, built from telkom_labor.dockerfile
HERE = os.path.dirname(os.path.abspath(__file__))
TESTS_DIR = os.path.join(HERE, "tesztek")    # "tests" in the English packages
if not os.path.isdir(TESTS_DIR) and os.path.isdir(os.path.join(HERE, "tests")):
    TESTS_DIR = os.path.join(HERE, "tests")
LAB_DIR = os.path.join(HERE, "lab")
SHARED = os.path.join(LAB_DIR, "shared")
DOCKERFILE = os.path.join(HERE, "telkom_labor.dockerfile")

try:                                  # "en" in the English packages (written by build.py), otherwise Hungarian
    with open(os.path.join(TESTS_DIR, "lang.txt"), encoding="utf-8") as _f:
        LANG = _f.read().strip()
except OSError:
    LANG = "hu"


def tr(hu, en):
    return en if LANG == "en" else hu

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(errors="replace")      # consoles that cannot show Hungarian letters
os.environ["DOCKER_CLI_HINTS"] = "false"      # no "What's next" adverts from Docker Desktop


def docker(*args, capture=False):
    return subprocess.run(["docker", *args], text=True, encoding="utf-8", errors="replace",
                          capture_output=capture, stdin=subprocess.DEVNULL)


def stream_docker(*args):
    """Runs docker and prints its output line by line (the container writes UTF-8); returns its exit code."""
    process = subprocess.Popen(["docker", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    lines = []
    try:
        for line in process.stdout:
            lines.append(line)
            print(line, end="", flush=True)
    except KeyboardInterrupt:
        process.terminate()
    process.wait()
    return process.returncode, "".join(lines)


def check_docker():
    if shutil.which("docker") is None:
        sys.exit(tr("Nem találom a Dockert. Telepítsd a Docker Desktopot:",
                    "Docker was not found. Install Docker Desktop:") + " https://www.docker.com/products/docker-desktop/")
    info = docker("info", capture=True)
    if info.returncode != 0:
        if "permission denied" in info.stderr.lower():
            sys.exit(tr("Nincs jogod a Docker használatához. Linuxon add hozzá magad a docker csoporthoz:\n"
                        "  sudo usermod -aG docker $USER\n"
                        "majd jelentkezz ki és be, és próbáld újra.",
                        "You may not use Docker. On Linux, add yourself to the docker group:\n"
                        "  sudo usermod -aG docker $USER\n"
                        "then log out and in, and try again."))
        sys.exit(tr("A Docker nem fut. Indítsd el a Docker Desktopot, várd meg, amíg elindul, és próbáld újra.",
                    "Docker is not running. Start Docker Desktop, wait until it has started, and try again."))


# Kathará is a bundled Python program: without UTF-8 it crashes on its progress bar when its output is not a
# Windows console (e.g. redirected), so it always gets UTF-8
KATHARA_ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")


def run_kathara(*args):
    """Kathará in the lab folder, writing to this terminal itself (as when students run it in class)."""
    return subprocess.run([kathara(), *args], cwd=LAB_DIR, env=KATHARA_ENV).returncode


def kathara():
    path = shutil.which("kathara")
    if path is None:
        sys.exit(tr("Nem találom a Katharát. Telepítsd:", "Kathará was not found. Install it:")
                 + " https://github.com/KatharaFramework/Kathara/wiki/Installation-Guides")
    return path


def valid_token(token):
    """Only the form: the tester looks the code up in its table."""
    if len(token) != 12 or not token.isalnum():
        sys.exit(tr("A kód a feladat Moodle kérdésében szereplő 12 karakter (a kis- és nagybetű számít). Másold ki pontosan.",
                    "The code is the 12 characters in the task's Moodle question (upper and lower case matter). "
                    "Copy it exactly."))


# ---------------------------------------------------------------- start / stop: the network

def lab_image_ok():
    """The image exists and is the midterm's (it has the DHCP server and Python; an old lab image does not)."""
    if docker("image", "inspect", LAB_IMAGE, capture=True).returncode != 0:
        return False
    probe = docker("run", "--rm", "--network", "none", "--entrypoint", "sh", LAB_IMAGE, "-c",
                   "command -v kea-dhcp4 && command -v python3", capture=True)
    return probe.returncode == 0


def build_lab_image():
    print(tr("A hálózat Docker-képének (telkom_labor) elkészítése. Az első alkalommal ez eltarthat néhány percig...",
             "Building the network's Docker image (telkom_labor). The first time this can take a few minutes..."),
          flush=True)
    code, _ = stream_docker("build", "-f", DOCKERFILE, "-t", LAB_IMAGE, HERE)
    if code != 0:
        sys.exit(tr("Nem sikerült elkészíteni a telkom_labor képet (lásd fent). Ellenőrizd az internetkapcsolatot,\n"
                    "és próbáld újra: python tests.py start",
                    "The telkom_labor image could not be built (see above). Check the internet connection,\n"
                    "and try again: python tests.py start"))


def start():
    kathara()
    if os.path.isdir(SHARED) and our_devices():
        print(tr("A hálózat már fut. Újraindítás: python tests.py stop, majd python tests.py start",
                 "The network is already running. To restart: python tests.py stop, then python tests.py start"))
        return
    if not lab_image_ok():
        build_lab_image()
    print(tr("A hálózat indítása (kathara lstart)...", "Starting the network (kathara lstart)..."), flush=True)
    if run_kathara("lstart", "--noterminal") != 0:
        sys.exit(tr("A hálózat nem indult el (lásd fent). Ha már fut, nem kell újra elindítani; újraindítás:\n"
                    "  python tests.py stop, majd python tests.py start",
                    "The network did not start (see above). If it is already running, no need to start it again;\n"
                    "to restart: python tests.py stop, then python tests.py start"))
    print(tr("\nA hálózat fut. Egy eszközbe egy MÁSIK ablakban, a lab mappában lépsz be:",
             "\nThe network is running. Enter a device in ANOTHER window, in the lab folder:"))
    print(tr("  kathara connect <eszköz>        (Windowson: .\\connect.bat <eszköz>)",
             "  kathara connect <device>        (on Windows: .\\connect.bat <device>)"))
    print(tr("Minden parancs, amit az eszközökön kiadsz, és az eszközök állapota a lab/shared mappába mentődik.",
             "Every command you type on the devices, and the devices' state, is saved in the lab/shared folder."))
    print(tr("Ellenőrzés bármikor: python tests.py check <KÓD>", "Check any time: python tests.py check <CODE>"))


def stop():
    run_kathara("lclean")
    print(tr("A hálózat leállt. A munkád naplója a lab/shared mappában megmaradt, a check továbbra is számol vele.",
             "The network is stopped. The record of your work stays in lab/shared, and check still counts it."))


# ---------------------------------------------------------------- check: record the devices, grade

def our_boots():
    """{device: set of boot ids} from the logs of this lab: a running device belongs to this lab if its
    current boot id is in its log (another Kathará lab may be running too)."""
    res = {}
    for name in os.listdir(SHARED):
        if name.endswith(".log"):
            ids = set()
            with open(os.path.join(SHARED, name), encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"ev": "boot"' in line:
                        start = line.find('"boot": "')
                        if start >= 0:
                            ids.add(line[start + 9:line.find('"', start + 9)])
            res[name[:-4]] = ids
    return res


def our_devices():
    """{name: container id} of the running devices of this lab: a device belongs to this lab if its current boot
    id is in its log here (another Kathará lab may be running too)."""
    listed = docker("ps", "-f", "label=app=kathara", "--format", '{{.ID}} {{.Label "name"}}', capture=True)
    boots = our_boots()
    found, lock = {}, threading.Lock()

    def one(cid, name):
        if name in boots:
            boot = docker("exec", cid, "cat", "/var/tmp/zh/boot", capture=True).stdout.strip()
            if boot and boot in boots[name]:
                with lock:
                    found[name] = cid

    threads = [threading.Thread(target=one, args=line.split()) for line in listed.stdout.splitlines()
               if len(line.split()) == 2]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return found


def record_devices():
    """Asks every running device of this lab to record its current state (also what was not typed in a
    terminal, e.g. a lab/<eszköz>.startup file). Returns the names of the recorded devices."""
    done, lock = [], threading.Lock()

    def one(name, cid):
        if docker("exec", cid, "/usr/local/bin/zh_rec", "check", capture=True).returncode == 0:
            with lock:
                done.append(name)

    threads = [threading.Thread(target=one, args=item) for item in our_devices().items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return sorted(done)


def check(token):
    valid_token(token)
    if not os.path.isfile(os.path.join(TESTS_DIR, "run.py")):
        sys.exit(tr("Nem találom a tesztek mappáját (vagy hiányos): ", "The tests folder is missing or incomplete: ")
                 + TESTS_DIR)
    if not os.path.isdir(SHARED):
        sys.exit(tr("Még nincs mit ellenőrizni: indítsd el a hálózatot (python tests.py start), és oldd meg a feladatokat.",
                    "Nothing to check yet: start the network (python tests.py start), and solve the tasks."))
    print(tr("== Az eszközök állapotának rögzítése", "== Recording the devices' state"))
    recorded = record_devices()
    if recorded:
        print(tr("Rögzítve: ", "Recorded: ") + ", ".join(recorded))
    else:
        print(tr("A hálózat nem fut: az utoljára rögzített állapotot értékelem.",
                 "The network is not running: grading the last recorded state."))
    print(tr("\n== Értékelés (az első alkalommal a Docker letölti a szükséges képet, ez eltarthat egy ideig)",
             "\n== Grading (the first time, Docker downloads the image it needs, this can take a while)"), flush=True)
    # the obfuscated tests contain an x86-64 runtime: Apple Silicon Macs run the image emulated
    code, output = stream_docker("run", "--rm", "--platform", "linux/amd64", "--network", "none",
                                 "-v", f"{TESTS_DIR}:/tesztek:ro", "-v", f"{SHARED}:/shared",
                                 "-e", f"TOKEN={token}", "-e", "PYTHONIOENCODING=utf-8",
                                 "-w", "/tesztek", IMAGE, "python", "-u", "run.py", "check")
    if code != 0 and "HIBA" not in output and "ERROR" not in output:
        if "can't open file '/tesztek/run.py'" in output:
            sys.exit(tr("A Docker nem látja a tesztek mappáját. Ha a Docker snapből van telepítve (Ubuntu),\n"
                        "akkor csak a home mappádban lévő fájlokat éri el: másold a csomagot a home mappádba,\n"
                        "és onnan indítsd.",
                        "Docker cannot see the tests folder. If Docker is installed from snap (Ubuntu), it only\n"
                        "reaches files in your home folder: copy the package into your home folder and run it there."))
        if "pyarmor_runtime.so: cannot open shared object file" in output:
            sys.exit(tr("A tesztek csak x86-64 (Intel) módban futnak, de a Docker más processzor-módban indította el\n"
                        "őket. Apple Silicon (M1/M2/M3...) Macen a Docker Desktopban kapcsold be:\n"
                        "Settings -> General -> Use Rosetta for x86_64/amd64 emulation on Apple Silicon,\n"
                        "indítsd újra a Docker Desktopot, és próbáld újra.",
                        "The tests run only in x86-64 (Intel) mode, but Docker started them in another processor\n"
                        "mode. On an Apple Silicon (M1/M2/M3...) Mac, turn on in Docker Desktop:\n"
                        "Settings -> General -> Use Rosetta for x86_64/amd64 emulation on Apple Silicon,\n"
                        "restart Docker Desktop, and try again."))
        sys.exit(tr("Az értékelés nem futott le (lásd fent).", "The grading did not run (see above)."))


def main():
    args = sys.argv[1:]
    if args == ["start"]:
        check_docker()
        start()
    elif args[:1] == ["check"] and len(args) == 2:
        check_docker()
        check(args[1])
    elif args == ["stop"]:
        check_docker()
        stop()
    else:
        print(HELP_EN if LANG == "en" else __doc__)


if __name__ == "__main__":
    main()
