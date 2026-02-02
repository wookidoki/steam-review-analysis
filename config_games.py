"""
대규모 게임 리스트 설정
다양한 장르, 규모, 상태의 게임들

목표: 20개+ 게임, 게임당 6개월 월별 데이터
"""

GAMES = {
    # =========================================================================
    # FPS / 경쟁 슈터 (치터, 밸런스, 매칭 이슈 많음)
    # =========================================================================
    "Counter-Strike 2": {
        "app_id": 730,
        "genre": "FPS_Competitive",
        "expected_issues": ["cheater", "matchmaking", "ranking"],
        "status": "live_service"
    },
    "PUBG Battlegrounds": {
        "app_id": 578080,
        "genre": "Battle_Royale",
        "expected_issues": ["cheater", "performance", "bot"],
        "status": "live_service"
    },
    "Apex Legends": {
        "app_id": 1172470,
        "genre": "Battle_Royale",
        "expected_issues": ["matchmaking", "server", "hacker"],
        "status": "live_service"
    },
    "Tom Clancy's Rainbow Six Siege": {
        "app_id": 359550,
        "genre": "FPS_Tactical",
        "expected_issues": ["toxic", "cheater", "balance"],
        "status": "live_service"
    },
    "Hunt: Showdown": {
        "app_id": 594650,
        "genre": "FPS_Extraction",
        "expected_issues": ["server", "performance", "matchmaking"],
        "status": "live_service"
    },

    # =========================================================================
    # RPG / 스토리 (버그, 성능, 스토리 이슈)
    # =========================================================================
    "Cyberpunk 2077": {
        "app_id": 1091500,
        "genre": "RPG_OpenWorld",
        "expected_issues": ["bug", "performance", "crash"],
        "status": "complete"  # DLC 완료
    },
    "Baldur's Gate 3": {
        "app_id": 1086940,
        "genre": "RPG_CRPG",
        "expected_issues": ["bug", "save", "multiplayer"],
        "status": "complete"
    },
    "Elden Ring": {
        "app_id": 1245620,
        "genre": "RPG_Soulslike",
        "expected_issues": ["performance", "pc_port", "balance"],
        "status": "complete"
    },
    "Starfield": {
        "app_id": 1716740,
        "genre": "RPG_SciFi",
        "expected_issues": ["boring", "empty", "performance"],
        "status": "live_service"
    },
    "Hogwarts Legacy": {
        "app_id": 990080,
        "genre": "RPG_Action",
        "expected_issues": ["performance", "content", "bug"],
        "status": "complete"
    },

    # =========================================================================
    # 인디 / 캐주얼 (안정적, 높은 만족도 예상)
    # =========================================================================
    "Stardew Valley": {
        "app_id": 413150,
        "genre": "Simulation_Farm",
        "expected_issues": ["multiplayer", "content"],  # 이슈 적음
        "status": "complete"
    },
    "Hades": {
        "app_id": 1145360,
        "genre": "Roguelike",
        "expected_issues": [],  # 거의 없음
        "status": "complete"
    },
    "Terraria": {
        "app_id": 105600,
        "genre": "Sandbox",
        "expected_issues": ["multiplayer"],
        "status": "complete"
    },
    "Hollow Knight": {
        "app_id": 367520,
        "genre": "Metroidvania",
        "expected_issues": ["difficulty"],  # 의도된 것
        "status": "complete"
    },
    "Celeste": {
        "app_id": 504230,
        "genre": "Platformer",
        "expected_issues": [],
        "status": "complete"
    },

    # =========================================================================
    # 멀티플레이어 / 서비스 (서버, 밸런스, 커뮤니티 이슈)
    # =========================================================================
    "Dota 2": {
        "app_id": 570,
        "genre": "MOBA",
        "expected_issues": ["toxic", "matchmaking", "smurf"],
        "status": "live_service"
    },
    "Rust": {
        "app_id": 252490,
        "genre": "Survival_PvP",
        "expected_issues": ["cheater", "toxic", "grind"],
        "status": "live_service"
    },
    "Dead by Daylight": {
        "app_id": 381210,
        "genre": "Horror_Asymmetric",
        "expected_issues": ["balance", "matchmaking", "toxic"],
        "status": "live_service"
    },
    "Valheim": {
        "app_id": 892970,
        "genre": "Survival_Coop",
        "expected_issues": ["content", "update"],
        "status": "early_access"
    },
    "Sea of Thieves": {
        "app_id": 1172620,
        "genre": "Adventure_Multiplayer",
        "expected_issues": ["griefer", "content", "server"],
        "status": "live_service"
    },

    # =========================================================================
    # 시뮬레이션 / 전략 (성능, UI, 깊이 이슈)
    # =========================================================================
    "Cities: Skylines II": {
        "app_id": 949230,
        "genre": "City_Builder",
        "expected_issues": ["performance", "dlc", "bug"],
        "status": "live_service"  # 출시 후 논란
    },
    "Civilization VI": {
        "app_id": 289070,
        "genre": "Strategy_4X",
        "expected_issues": ["dlc", "ai", "turn_time"],
        "status": "complete"
    },
    "Planet Zoo": {
        "app_id": 703080,
        "genre": "Management",
        "expected_issues": ["dlc", "performance"],
        "status": "live_service"
    },
    "Football Manager 2024": {
        "app_id": 2252570,
        "genre": "Sports_Management",
        "expected_issues": ["update", "feature"],
        "status": "annual"
    },

    # =========================================================================
    # 논란 / 실패작 (비교용 - 낮은 건강도 예상)
    # =========================================================================
    "The Day Before": {
        "app_id": 1372880,
        "genre": "Survival_MMO",
        "expected_issues": ["scam", "lie", "refund"],
        "status": "dead"  # 서비스 종료
    },
    "Skull and Bones": {
        "app_id": 2656280,
        "genre": "Action_Pirate",
        "expected_issues": ["boring", "content", "price"],
        "status": "live_service"
    },
    "Redfall": {
        "app_id": 1294810,
        "genre": "FPS_Coop",
        "expected_issues": ["bug", "ai", "boring"],
        "status": "abandoned"  # 지원 중단
    },
}

# 총 27개 게임
# 장르 분포: FPS 5, RPG 5, 인디 5, 멀티 5, 시뮬 4, 논란 3

# 수집 설정
COLLECTION_CONFIG = {
    "reviews_per_month": 500,      # 월별 수집 목표
    "months_to_collect": 6,        # 6개월치
    "language": "english",
    "min_playtime_hours": 1,       # 최소 1시간 플레이
}

# 예상 총 데이터
# 27 games × 500 reviews × 6 months = 81,000 reviews
