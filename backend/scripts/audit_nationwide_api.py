from fastapi.testclient import TestClient
from backend.app.main import app

places = """census-town-803162 census-town-803194 census-town-803168 lgd-urban-251488 lgd-urban-251530 lgd-state-7
census-town-800522 census-town-802484 census-town-803339 lgd-urban-251664 census-town-801742 census-town-801627
census-town-800013 census-town-800047 census-town-801544 census-town-803288 census-town-804041 census-town-627038""".split()
with TestClient(app) as client:
    duplicate = client.get("/api/geography/search", params={"q":"Rajgarh","scope":"cities"}).json()["items"]
    found=[r for r in duplicate if r["name"]=="Rajgarh (NP)"]
    assert len({r["id"] for r in found})==len({tuple(p["id"] for p in r["parents"]) for r in found})==3
    catalog=client.get("/api/map-layers").json()
    assert len(catalog)==23
    for layer in catalog:
        r=client.get("/api/map-layers/"+layer); assert r.status_code==200,(layer,r.status_code)
        data=r.json()
        assert any((data["values"],data["points"],data.get("settlements")))
        print(layer,len(data["values"]),len(data.get("settlements",{})),len(data["points"]),flush=True)
    for place in places:
        geo=client.get("/api/geography/locations/"+place)
        assert geo.status_code==200 and geo.json()["id"]==place
        baseline=client.get("/api/simulations/baselines/"+place)
        assert baseline.status_code==200,(place,baseline.status_code,baseline.text)
        data=baseline.json()
        assert all(p["location_id"]==place for p in data["provenance"].values())
        spatial=client.get("/api/spatial-statistics/locations/"+place)
        assert spatial.status_code==200
        print(place,geo.json()["name"],",".join(data["available"]) or "no simulation baseline",spatial.json()["total"],flush=True)
    print("PASS: 23 layer slices, 18 representative geography/baseline/spatial routes and duplicate-name context")
