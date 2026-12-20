# Macro Tab

Blender の3Dビューポート サイドバー（Nパネル）に、**よく使う操作をワンクリックで実行するボタン**や、よく切り替える設定を並べる拡張機能です。
何を並べるかは **設定ファイル `MacroTab.json` 1つ** で決まり、1つの機能が1ブロックです。
ブロックを足す・消すだけで機能を足し引きでき、アドオンの作り直しや再インストールは要りません。保存すればすぐパネルに反映されます。

*English: a Blender extension that shows one-click macro buttons and settings in the 3D Viewport sidebar. Which ones appear is decided by a single external file, `MacroTab.json`: one feature = one block, so you add or remove features by editing that file (no reinstall; it reloads on save). See "[English summary](#english-summary)".*

## できること

- Blender のオペレーター（`uv.unwrap` など何でも）をボタンにして、引数つきで実行する
- シーンの設定（スナップ、背景透過など）をチェックボックスやスライダーとしてパネルに置く
- 区切り線（splitter）やすき間（spacer）で見やすく分け、`category` で折りたためるグループにする（入れ子もできる）
- 「リギング」「アニメーション」のような **リスト（プリセット）** で、表示するブロックの組み合わせをドロップダウンで切り替える
- 書き間違いは、パネルに理由つきで表示する（壊れたブロックだけ外し、ほかはそのまま使える）
- ラベルと説明は `{ "en": "...", "ja": "..." }` で言語別に書ける。**言語は「自動（Blender に合わせる）/ English / 日本語」から明示的に選べる**（パネルのメニュー v →「Language」、またはプリファレンス）
- 同梱の道具（リグ・アニメーション・メッシュ用の11個）は、きちんとしたオペレーター（元に戻す対応、実行できない状況ではボタンが灰色）

## インストール

Blender 4.2 以降（Extensions 形式）。動作確認: Blender 4.5.16 LTS と 5.3.0（それ以外の版は未確認）。

1. [リリースのページ](https://github.com/Wolfcrafter321/blender-macro-tab/releases/latest) から `macro_tab-<版>.zip` をダウンロードする。
2. Blender の「プリファレンス → Get Extensions → 右上の v → ディスクからインストール...」で、ダウンロードした zip を選ぶ。
   コマンドで入れるなら: `blender --command extension install-file -r user_default --enable macro_tab-<版>.zip`
3. 3Dビューポートで `N` を押し、サイドバーの「Macro Tab」タブを開く。

新しい版に上げるときも同じ手順です。設定ファイルは拡張の外にあるので、入れ直しても消えません。

## 使い方

- 一番上のドロップダウンで **リスト** を切り替えます。右の ⟳ は再読み込み、右端の v のメニューに「コンフィグを開く」「初期状態に戻す」「AI用の説明をコピー」などがあります。
- 最初は **初期のブロック**（同梱の `defaults/MacroTab.json`）が表示されます。「Create my config」を押すと、それをもとに自分用の設定ファイルができて開きます。
- 設定ファイルを編集して保存すると、パネルにすぐ反映されます（プリファレンスで自動読み込みを切ることもできます）。
- ボタンは、いまの状況で実行できないとき（選択が足りない、モードが違う）に灰色になります。ツールチップに説明が出ます。
- グループは Blender 標準のパネルです。見出しの矢印を押して折りたためます。**矢印の上をドラッグすると、マウスを離すまで複数のグループをまとめて折りたたみ・展開できます。**

## 設定ファイルの場所と書き方

場所: `~/.blender-macro-tab/MacroTab.json`（Windows では `C:\Users\<名前>\.blender-macro-tab\MacroTab.json`）。
変えたいときは、プリファレンスの「Config File」か、環境変数 `MACRO_TAB_CONFIG`（優先順位: プリファレンス > 環境変数 > 既定）。
選んだリストと言語は、同じフォルダの `MacroTabState.json` に保存されます（折りたたみの状態は Blender が持ちます）。

```jsonc
{
  "items": [
    // 1つの機能 = 1ブロック。足すときはブロックを足し、消すときはブロックごと消す
    { "id": "unwrap", "type": "button", "label": { "en": "Unwrap", "ja": "展開" }, "category": "UV",
      "operator": "uv.unwrap", "args": { "method": "ANGLE_BASED", "margin": 0.01 } },
    { "id": "snap", "type": "prop", "label": "Snap", "path": "scene.tool_settings.use_snap" }
  ],
  "lists": [
    { "id": "modeling", "label": "Modeling", "items": ["unwrap", "snap"] }
  ]
}
```

- コメントと末尾のカンマは書けます。
- 消さずに隠したいときは `"enabled": false`。
- エディタで開くと補完と警告が出ます（`"$schema"` に [schemas/macro-tab.schema.json](schemas/macro-tab.schema.json) を指定）。
- 同梱ブロックの一覧と全部の書き方は [macro_tab/AI_GUIDE.ja.md](macro_tab/AI_GUIDE.ja.md)（英語版 [AI_GUIDE.md](macro_tab/AI_GUIDE.md)）。

### ブロックの種類

| type | 内容 | 主なキー |
| --- | --- | --- |
| `button` | Blender のオペレーターを実行するボタン | `operator`、`args`、`context`（`INVOKE_DEFAULT` でダイアログを開く）、`icon`、`confirm`（実行前の確認文） |
| `button`（`script`） | `.py` ファイルを実行するボタン。**初期は無効**（下記） | `script` |
| `prop` | 設定をパネルに表示（チェックボックス、スライダーなど） | `path`（例 `scene.render.film_transparent`）、`slider`、`toggle`、`expand`、`icon` |
| `splitter` | 区切り線 | `label` |
| `spacer` | すき間 | `size`（`small` / `medium` / `large`） |

どの種類にも `id`（必須、重ならない名前）、`label`、`description`、`category`、`enabled` を書けます。

### 同梱のオペレーター

| operator | 内容 |
| --- | --- |
| `macro_tab.set_deform` | アクティブなアーマチュアの全ボーンの Deform を ON/OFF（`args: {"deform": false}`） |
| `macro_tab.clear_vertex_groups` | 選択メッシュの頂点グループをすべて削除 |
| `macro_tab.rename_mesh_data` | 選択メッシュのデータ名をオブジェクト名にそろえる |
| `macro_tab.bone_cubes` / `macro_tab.bone_spheres` | ボーンごとにキューブ／スフィアを作り、そのボーンの頂点グループにウェイト 1.0 |
| `macro_tab.add_copy_transforms` | ポーズモード: 選択ボーンに、`<名前> IK` / `<名前> FK`（`_IK` / `_FK` も可）への Copy Transforms を追加 |
| `macro_tab.copy_armature_motion` | アーマチュアを2つ選択（アクティブが受け側）: 同名ボーンに Copy Location/Rotation/Scale。`args: {"space": "POSE" か "LOCAL"}` |
| `macro_tab.child_of_by_name` | ポーズモード: もう一方のアーマチュアの同名ボーンへ Child Of |
| `macro_tab.clear_bone_constraints` | ボーンのコンストレイントを削除（`args: {"selected_only": true}` で選択ボーンだけ） |
| `macro_tab.toggle_bone_constraints` | ボーンのコンストレイントの ON/OFF 切り替え |
| `macro_tab.bake_to_named_clip` | 名前を付けてベイクし、同名の NLA トラックへプッシュダウン（`"context": "INVOKE_DEFAULT"`） |

## 言語

パネルのメニュー（v）→「Language」、またはプリファレンスで、**自動 / English / 日本語** を選びます（Blender の表示言語とは別に決められます）。選んだ言語は、次のものに効きます。

- パネル・メニュー・設定画面の文言
- ブロックの `label` / `description`（`{ "en", "ja" }` で書いたもの）と、同梱オペレーターのツールチップ
- 「AI用の説明をコピー」で渡す手引き（日本語を選ぶと日本語版 `AI_GUIDE.ja.md`、それ以外は英語版 `AI_GUIDE.md`。AI にも選んだ言語で返答するよう書いてあります）
- 「初期状態に戻す」「自分用のコンフィグを作る」で書き出す設定ファイルの先頭の説明コメント

「自動」は Blender が日本語なら日本語、それ以外は英語です。選択は `MacroTabState.json` に保存されます。
設定の書き間違いなどのエラーメッセージ（技術的な文）と、パネル上部のタイトルや Blender の検索（F3）に出るオペレーター名は、Blender 側の言語に従います。

## AI に頼む

1. v のメニューの「AI用の説明をコピー」を押す。設定ファイルの場所と書き方が、選んだ言語でクリップボードに入ります。
2. 自分の AI（Claude、ChatGPT など）に貼り付けて、やりたいことを書き足す（例: 「UVのボタンに、シャープをシームにするボタンを足して」「リギング用のリストを作って」）。
3. AI が書いたブロックを設定ファイルに反映して保存する（AI がファイルを直接編集できるならそのまま任せてOK）。
4. パネルに赤い枠が出たら、その文をそのまま AI に伝えれば直してもらえます。

## 安全について

- ボタンから実行できるのは **Blender のオペレーターだけ**です。以前の版のように、設定ファイルの文字列を `exec` で実行することはありません。
- `script` ブロック（`.py` ファイルを実行）は、**プリファレンスの「Allow Script Blocks」を入れたときだけ**動きます（初期は切）。ファイルはあなたの権限で何でもできるので、自分で書いた・信頼できるものにだけ使ってください。
- このアドオンが読み書きするのは、設定フォルダ（既定 `~/.blender-macro-tab`）だけです（拡張機能の「ファイルのアクセス」権限として宣言しています）。

## 以前の版（v2、`load on startup.py` ＋ `program` 文字列）から移る

以前の `MacroTab.json`（`{"カテゴリ": [{"name", "program"}]}`）は、新しい形式に変換できます。

```powershell
python tools\migrate_legacy.py 古いMacroTab.json 新しいMacroTab.json
```

既知の関数呼び出しと、引数が単純な値の `bpy.ops.<カテゴリ>.<名前>(...)` はボタンのブロックになります。それ以外（任意のコード、`print` など）は「skipped」と表示して取り込みません。
変換した `MacroTab.json` を `~/.blender-macro-tab/` に置き、古い `scripts/addons/load on startup.py` は Blender のアドオン一覧で無効にして削除してください。

## 開発

```powershell
# 単体テスト（Blender なしで動く）
cd tests; python -I -m unittest discover -s . -p "test_*.py"
# 設定の検査
python tools\check_config.py [MacroTab.json]
# 全部（Blender 版も、-Gui で実画面も）
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Python python -Blender "C:\...\blender.exe" -Gui
# 拡張機能の zip を作る（--blender を付けると Blender 公式のビルダーで検証もする）
python tools\build.py [--blender C:\...\blender.exe]
```

構成と、新しい種類の足し方は [AGENTS.md](AGENTS.md)。変更履歴は [CHANGELOG.md](CHANGELOG.md)。

### リリースの出し方

1. `macro_tab/blender_manifest.toml` と `macro_tab/__init__.py`（`bl_info`）の version を上げ、`CHANGELOG.md` に `## <版>` の見出しで変更点を書いて main に push する。
2. 同じ版のタグを push する（例: `git tag v1.0.0 && git push origin v1.0.0`）。
3. GitHub Actions がテストのあと zip を作り、リリースに添付します。

## ライセンス

GPL-3.0-or-later（[LICENSE](LICENSE)）。Blender の拡張機能は GPL 互換が条件のため、Blender 本体と同じ系統にしています。

作成: Wolfy（Wolfcrafter321）、Claude、ChatGPT

## English summary

- **What**: a sidebar panel (N panel > "Macro Tab") whose content comes from one external file, `~/.blender-macro-tab/MacroTab.json`. One feature = one block (`button`, `prop`, `splitter`, `spacer`); add or delete blocks to add or remove features. Saving the file updates the panel; broken blocks are skipped with a visible reason.
- **Buttons run real operators** (`"operator": "uv.unwrap", "args": {...}`), never exec'd strings. 11 built-in rig/animation/mesh operators are included.
- **Install**: Blender 4.2+ (tested 4.5.16, 5.3.0). Download `macro_tab-<version>.zip` from Releases, then Preferences > Get Extensions > (v) > Install from Disk.
- **Lists** switch which blocks are shown. **Language** (Auto / English / 日本語) is chosen explicitly in the panel menu or the preferences, independently of Blender's language. **Copy Guide for AI** puts the config location and syntax on the clipboard, in the chosen language (and tells the AI to answer in it).
- **Safety**: `script` blocks stay off unless "Allow Script Blocks" is enabled in the add-on preferences.
- **License**: GPL-3.0-or-later.
