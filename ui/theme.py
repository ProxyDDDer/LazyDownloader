from app.paths import res_path

STYLES = res_path("ui/styles")

def stylesheet() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(STYLES.glob("*.qss")))