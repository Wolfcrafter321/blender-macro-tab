"""Japanese UI strings. English (the msgid itself) is the source language. Pure Python.

Two mechanisms, because the language can be chosen in Macro Tab independently of Blender's:
- tr(text, lang): used for everything Macro Tab draws itself (drawn with translate=False).
- build(): a dictionary for bpy.app.translations, so operator names/tooltips that Blender draws
  (F3 search, the bake dialog's field names) follow Blender's own language.
"""

TEXT_JA = {
    # panel / menus
    "Macro Tab": "マクロタブ",
    "All blocks": "すべてのブロック",
    "Showing the default blocks.": "初期のブロックを表示しています。",
    "Create my config": "自分用のコンフィグを作る",
    "Nothing to show.": "表示するものがありません。",
    "Language": "言語",
    "Auto (follow Blender)": "自動（Blender に合わせる）",
    "English": "English",
    "Japanese": "日本語",
    "unavailable": "使えません",
    "Reload Config": "コンフィグを再読み込み",
    "Open Config File": "コンフィグを開く",
    "Reset Config to Defaults": "コンフィグを初期状態に戻す",
    "Open Config Folder": "コンフィグのフォルダを開く",
    "Copy Guide for AI": "AI用の説明をコピー",
    # preferences
    "Config File": "コンフィグのファイル",
    "In use": "使用中",
    "Reload When Saved": "保存したら自動で読み込む",
    "Allow Script Blocks": "scriptブロックを許可",
    "Script blocks can run any Python file named in your config.": "scriptブロックは、コンフィグに書かれた任意のPythonファイルを実行できます。",
    # operators / properties (also used by Blender's own translation of bl_label)
    "Show List": "リストを表示",
    "Fold / Unfold": "折りたたみ",
    "Set Language": "言語を設定",
    "Add Copy Transforms (IK/FK)": "Copy Transforms を追加（IK/FK）",
    "Copy Motion Between Armatures": "アーマチュア間で動きをコピー",
    "Child Of by Bone Name": "同名ボーンに Child Of",
    "Clear Bone Constraints": "ボーンのコンストレイントを削除",
    "Cubes on Bones": "ボーンにキューブ",
    "Spheres on Bones": "ボーンにスフィア",
    "Set Bone Deform": "ボーンの Deform を設定",
    "Toggle Bone Constraints": "ボーンのコンストレイントを切り替え",
    "Bake to Named Clip": "名前を付けてクリップにベイク",
    "Rename Mesh Data to Object Name": "メッシュデータ名をオブジェクト名にする",
    "Clear All Vertex Groups": "頂点グループをすべて削除",
    "Script blocks are off": "scriptブロックは無効です",
    "Allow and Run": "許可して実行",
    "This button runs a Python script file:": "このボタンは Python のスクリプトファイルを実行します:",
    "A script can do anything on this computer. Run it only if you trust it.": "スクリプトはこのコンピューターで何でもできます。信頼できるときだけ実行してください。",
    "Allow and Run turns on 'Allow Script Blocks' in the add-on preferences.": "「許可して実行」を押すと、アドオンのプリファレンスの「scriptブロックを許可」がオンになります。",
    "Name": "名前",
    "Start": "開始",
    "End": "終了",
}

# Tooltips of the built-in operators, shown when a block has no "description" of its own.
DESCRIPTION_JA = {
    "macro_tab.add_copy_transforms": "選択したポーズボーンに、IK / FK の相手ボーン（<名前> IK、<名前>_IK、<名前> FK、<名前>_FK）への Copy Transforms を追加します",
    "macro_tab.copy_armature_motion": "アーマチュアを2つ選択（アクティブが受け側）。同名ボーンに、もう一方を追従する Copy Location / Rotation / Scale を追加します",
    "macro_tab.child_of_by_name": "ポーズモードで、アクティブなアーマチュアのボーンと、もう1つのアーマチュアを選択。選択ボーンに、同名ボーンへの Child Of を追加します",
    "macro_tab.clear_bone_constraints": "アクティブなアーマチュアの全ボーン（または選択ボーンだけ）のコンストレイントを削除します",
    "macro_tab.bone_cubes": "ボーンごとに、ボーンに沿ったキューブを作り、そのボーンの頂点グループにウェイト1.0を割り当てます",
    "macro_tab.bone_spheres": "ボーンの根元にスフィアを作り、そのボーンの頂点グループにウェイト1.0を割り当てます",
    "macro_tab.set_deform": "アクティブなアーマチュアの全ボーンの Deform を ON / OFF にします",
    "macro_tab.toggle_bone_constraints": "選択ポーズボーン（未選択なら全ボーン）のコンストレイントをミュート／解除します。1つでも有効なら、全部ミュートします",
    "macro_tab.bake_to_named_clip": "アーマチュアのポーズをビジュアルキーイングでベイクし、同名の NLA トラックにプッシュダウンします。範囲の初期値は今のアクションの範囲です",
    "macro_tab.rename_mesh_data": "選択したメッシュオブジェクトのメッシュデータ名を、オブジェクト名と同じにします",
    "macro_tab.clear_vertex_groups": "選択したメッシュオブジェクトの頂点グループをすべて削除します",
}


def tr(text, lang):
    """Text for the UI language ("en" or "ja"). Unknown texts stay as they are."""
    if lang == "ja":
        return TEXT_JA.get(text, text)
    return text


def description(idname, lang):
    """Japanese tooltip of a built-in operator, or None (use Blender's own English description)."""
    return DESCRIPTION_JA.get(idname) if lang == "ja" else None


def build():
    table = {}
    for source, target in TEXT_JA.items():
        table[("*", source)] = target
        table[("Operator", source)] = target
    return {"ja_JP": table}
