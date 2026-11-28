Kathará zárthelyi – a feladat a Moodle kérdésben van, ez a csomag a hálózatot és az ellenőrzést tartalmazza.

Kell hozzá: Docker Desktop (fusson!), Kathará, Python. A parancsokat ebben a mappában add ki (ahol a tests.py van):

  python tests.py start            elindítja a hálózatot (az első alkalommal elkészíti a telkom_labor
                                   Docker-képet, ez eltarthat néhány percig)
  python tests.py check <KÓD>      értékeli a megoldásodat, és kiírja a kódokat a Moodle kvízhez
                                   (a <KÓD> a feladat Moodle kérdésében szerepel; bármikor futtathatod)
  python tests.py stop             leállítja a hálózatot

Belépés egy eszközbe, egy MÁSIK ablakban, a lab mappában:
  kathara connect <eszköz>         vagy Windowson: .\connect.bat <eszköz>

Minden parancs, amit az eszközökön kiadsz, és az eszközök állapota a lab/shared mappába mentődik: ezt a mappát
ne töröld, és a fájljait ne szerkeszd kézzel. A ZH végén a lab/shared mappát tömörítve (zip) töltsd fel a Moodle-be.
