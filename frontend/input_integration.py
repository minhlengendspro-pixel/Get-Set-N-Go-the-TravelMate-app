def build_recommendation_arguments(context):
    destination = context["destination"]
    tags = context["tags"]
    mode = context["mode"]
    if destination.strip() == "":
        raise ValueError(
            "Điểm đến không được để trống."
        )
    if len(tags) == 0:
        raise ValueError(
            "Cần ít nhất một tag để gợi ý địa điểm."
        )
    arguments = {
        "destination": destination,
        "interests": tags,
        "mode": mode
    }
    return arguments

def build_scheduler_context(context):
    scheduler_context = {
        "destination": context["destination"],
        "duration": context["duration"],
        "tags": context["tags"]
    }
    return scheduler_context