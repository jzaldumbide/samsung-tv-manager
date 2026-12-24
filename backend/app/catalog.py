from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogApp:
    key: str
    name: str
    rest_id: str | None
    sdb_app_id: str | None
    category: str
    accent: str
    monogram: str
    favorite_default: bool = False


# Curated catalog of popular Samsung Tizen Smart TV applications.
# Numeric REST IDs enable live running/visible status, launch (POST), and close (DELETE)
# over the local network without requiring Developer Mode / SDB.
SAMSUNG_APP_CATALOG: tuple[CatalogApp, ...] = (
    CatalogApp(
        key="youtube",
        name="YouTube",
        rest_id="111299001912",
        sdb_app_id="9Ur5IzDKqV.TizenYouTube",
        category="Video",
        accent="#FF2D2D",
        monogram="YT",
        favorite_default=True,
    ),
    CatalogApp(
        key="disney_plus",
        name="Disney+",
        rest_id="3201901017640",
        sdb_app_id="MCmYXNxgcu.DisneyPlus",
        category="Streaming",
        accent="#1E6CFF",
        monogram="D+",
        favorite_default=True,
    ),
    CatalogApp(
        key="plex",
        name="Plex",
        rest_id="3201512006963",
        sdb_app_id="kIciSQlYEM.plex",
        category="Media Local",
        accent="#E5A00D",
        monogram="PX",
        favorite_default=True,
    ),
    CatalogApp(
        key="spotify",
        name="Spotify",
        rest_id="3201606009684",
        sdb_app_id="rJeHak5zRg.Spotify",
        category="Música",
        accent="#1DB954",
        monogram="SP",
        favorite_default=True,
    ),
    CatalogApp(
        key="netflix",
        name="Netflix",
        rest_id="11101200001",
        sdb_app_id="org.tizen.netflix-app",
        category="Streaming",
        accent="#E50914",
        monogram="NF",
        favorite_default=True,
    ),
    CatalogApp(
        key="prime_video",
        name="Prime Video",
        rest_id="3201512006785",
        sdb_app_id="evKhCgZelL.AmazonIgnitionLauncher2",
        category="Streaming",
        accent="#00A8E1",
        monogram="PV",
        favorite_default=True,
    ),
    CatalogApp(
        key="hbo_max",
        name="HBO Max",
        rest_id="3202301029760",
        sdb_app_id="5b8c3eb16b.BeamCTVDev",
        category="Streaming",
        accent="#6B46FF",
        monogram="MX",
        favorite_default=True,
    ),
    CatalogApp(
        key="apple_tv",
        name="Apple TV+",
        rest_id="3202106024097",
        sdb_app_id="Y6A54cEa22.AppleTV",
        category="Streaming",
        accent="#9CA3AF",
        monogram="TV",
        favorite_default=False,
    ),
    CatalogApp(
        key="paramount_plus",
        name="Paramount+",
        rest_id="3202110025305",
        sdb_app_id="rJyOSqC6Up.PPlusIntl",
        category="Streaming",
        accent="#0064FF",
        monogram="P+",
        favorite_default=False,
    ),
    CatalogApp(
        key="pluto_tv",
        name="Pluto TV",
        rest_id="3201808016802",
        sdb_app_id="X1pKpFCiUu.PlutoTV",
        category="TV Gratis",
        accent="#CA8A04",
        monogram="PL",
        favorite_default=False,
    ),
    CatalogApp(
        key="tubi",
        name="Tubi",
        rest_id="3201504001965",
        sdb_app_id="3KA0pm7a7V.TubiTV",
        category="TV Gratis",
        accent="#FA382F",
        monogram="TB",
        favorite_default=False,
    ),
    CatalogApp(
        key="vix",
        name="ViX",
        rest_id="3202009021815",
        sdb_app_id="n3LrtEeQNd.Univision",
        category="Streaming",
        accent="#FF6600",
        monogram="VX",
        favorite_default=False,
    ),
    CatalogApp(
        key="directv_go",
        name="DIRECTV GO",
        rest_id="3201809016982",
        sdb_app_id="EaGGpf2w1Z.dtvlatam",
        category="TV en Vivo",
        accent="#009FDB",
        monogram="DG",
        favorite_default=False,
    ),
    CatalogApp(
        key="mcafee",
        name="McAfee Security for TV",
        rest_id="3201612011418",
        sdb_app_id="WzRWFxovpO.MMSTizenWebApp",
        category="Seguridad",
        accent="#C01818",
        monogram="MC",
        favorite_default=False,
    ),
    CatalogApp(
        key="browser",
        name="Internet",
        rest_id="org.tizen.browser",
        sdb_app_id="org.tizen.browser",
        category="Utilidad",
        accent="#38BDF8",
        monogram="WEB",
        favorite_default=False,
    ),
)

# Common Samsung Tizen numeric REST ID variants across model years (2016–2025)
ALTERNATE_REST_IDS: dict[str, list[str]] = {
    "netflix": ["11101200001", "3201907018807"],
    "prime_video": ["3201512006785", "3201910019365"],
    "hbo_max": ["3202301029760", "3201601007230"],
    "apple_tv": ["3202106024097", "3201807016597"],
    "paramount_plus": ["3202110025305", "3201908019041", "3201710014981"],
    "youtube": ["111299001912"],
    "disney_plus": ["3201901017640"],
    "plex": ["3201512006963"],
    "spotify": ["3201606009684"],
    "pluto_tv": ["3201808016802"],
    "tubi": ["3201504001965"],
    "vix": ["3202009021815"],
    "directv_go": ["3201809016982"],
    "mcafee": ["3201612011418"],
    "browser": ["org.tizen.browser"],
}

CATALOG_BY_KEY: dict[str, CatalogApp] = {app.key: app for app in SAMSUNG_APP_CATALOG}

CATALOG_BY_REST_ID: dict[str, CatalogApp] = {}
for _app in SAMSUNG_APP_CATALOG:
    for _rid in ALTERNATE_REST_IDS.get(_app.key, [_app.rest_id] if _app.rest_id else []):
        if _rid:
            CATALOG_BY_REST_ID[_rid] = _app

CATALOG_BY_SDB_ID: dict[str, CatalogApp] = {
    app.sdb_app_id: app for app in SAMSUNG_APP_CATALOG if app.sdb_app_id
}
