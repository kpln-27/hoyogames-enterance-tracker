"""Supported international HoYoLAB game records."""

GAMES = {
    "genshin": "Genshin Impact",
    "hsr": "Honkai: Star Rail",
    "zzz": "Zenless Zone Zero",
}
CARD_IDS = {GAMES["genshin"]: 2, GAMES["hsr"]: 6, GAMES["zzz"]: 8}
REGIONS = {
    GAMES["genshin"]: {
        "os_usa": "America",
        "os_euro": "Europe",
        "os_asia": "Asia",
        "os_cht": "TW, HK, MO",
    },
    GAMES["hsr"]: {
        "prod_official_usa": "America",
        "prod_official_eur": "Europe",
        "prod_official_asia": "Asia",
        "prod_official_cht": "TW, HK, MO",
    },
    GAMES["zzz"]: {
        "prod_gf_us": "America",
        "prod_gf_eu": "Europe",
        "prod_gf_jp": "Asia",
        "prod_gf_sg": "TW, HK, MO",
    },
}
