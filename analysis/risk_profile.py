def get_risk_profile(risk_preference: str) -> dict:
    profiles = {
        "保守": {
            "initial_position_cap": "10%-15%",
            "max_position_cap": "30%",
            "require_index_risk_not_high": True,
            "require_news_verified": True,
            "stop_loss_required": True,
            "allow_conditional_buy_under_negative_news": False,
        },
        "平衡": {
            "initial_position_cap": "20%",
            "max_position_cap": "40%-50%",
            "require_index_risk_not_high": True,
            "require_news_verified": False,
            "stop_loss_required": True,
            "allow_conditional_buy_under_negative_news": False,
        },
        "激进": {
            "initial_position_cap": "20%-30%",
            "max_position_cap": "60%",
            "require_index_risk_not_high": False,
            "require_news_verified": False,
            "stop_loss_required": True,
            "allow_conditional_buy_under_negative_news": True,
        },
    }
    return profiles.get(risk_preference, profiles["平衡"])
