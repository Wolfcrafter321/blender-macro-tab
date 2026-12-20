"""Where the external files live. Pure Python (testable without Blender).

Config and state are kept OUTSIDE the add-on package so that updating or reinstalling the add-on
never loses them (and so the package folder can stay read-only, as Blender Extensions require).
Default folder: ~/.blender-macro-tab/   (same idea as ~/.vscode-quick-control/)
"""
import os

CONFIG_NAME = "MacroTab.json"
STATE_NAME = "MacroTabState.json"
ENV_CONFIG = "MACRO_TAB_CONFIG"  # full path of the config file; overrides the default location


def expand(path):
    return os.path.abspath(os.path.expanduser(os.path.expandvars(path)))


def config_path(override=""):
    """Config file path. Priority: add-on preference (override) > $MACRO_TAB_CONFIG > ~/.blender-macro-tab/."""
    if override and override.strip():
        return expand(override.strip())
    env = os.environ.get(ENV_CONFIG, "").strip()
    if env:
        return expand(env)
    return os.path.join(os.path.expanduser("~"), ".blender-macro-tab", CONFIG_NAME)


def state_path(config_file):
    return os.path.join(os.path.dirname(config_file), STATE_NAME)


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def write_text_atomic(path, text):
    """Write via a temp file so a crash never leaves a half-written config."""
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(temp, path)


def defaults_text(package_dir, lang):
    """Default config text: a header comment in the chosen language ("en" / "ja") + the shared body."""
    base = os.path.join(package_dir, "defaults")
    header_file = os.path.join(base, "header.ja.txt" if lang == "ja" else "header.en.txt")
    return read_text(header_file) + read_text(os.path.join(base, "MacroTab.json"))


AI_REQUEST_HEAD = {
    "ja": "【私の希望】（この下の行に書いてから送ってください）\n\n\n\n",
    "en": "[MY REQUEST] (write it on the lines below, then send)\n\n\n\n",
}
AI_REQUEST_INTRO = {
    "ja": ("---\n"
           "上の【私の希望】のとおりに、Blender アドオン Macro Tab の設定ファイル（MacroTab.json）を編集してください。\n"
           "書き方・使えるブロックは、この下の説明のとおりです。希望があいまいなら、先に質問してください。\n"
           "編集後の MacroTab.json 全体を、そのまま貼り付けられる形で出してください。\n\n"),
    "en": ("---\n"
           "Edit the Blender add-on Macro Tab's config file (MacroTab.json) as described in [MY REQUEST] above.\n"
           "How to write it and which blocks exist are described below. If my request is unclear, ask first.\n"
           "Give me the whole edited MacroTab.json, ready to paste.\n\n"),
}


def ai_guide_text(package_dir, lang, config_file):
    """Text for "Copy Guide for AI". The user's own request goes first (an empty spot at the very top,
    so right after pasting they can type what they want), then the task, then where the config is and how to write it."""
    lang = "ja" if lang == "ja" else "en"
    where = "設定ファイル" if lang == "ja" else "Config file"
    guide = read_text(os.path.join(package_dir, "AI_GUIDE.ja.md" if lang == "ja" else "AI_GUIDE.md"))
    return AI_REQUEST_HEAD[lang] + AI_REQUEST_INTRO[lang] + f"{where}: {config_file}\n\n" + guide
