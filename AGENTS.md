# AGENTS.md — このリポジトリで作業する AI へ

## まず確認すること: それは本当にコードの変更か

ユーザーの「〇〇のボタンを足したい／消したい」は、ほとんどの場合 **設定ファイルの編集で済みます**
（`~/.blender-macro-tab/MacroTab.json`。書き方は `macro_tab/AI_GUIDE.md`）。
機能を足すたびに拡張を作り直さないのが、この拡張の方針です。

- 既存の種類（button / prop / splitter / spacer）と、Blender 標準のオペレーターで表せるなら、設定ファイルにブロックを足すだけにする。
- Blender に無い処理が要るときだけ、`macro_tab/actions/` にオペレーターを足す（下記）。
- 既存の種類で表せないときだけ、新しい種類を足す（下記）。

## 構成

```
macro_tab/                拡張機能そのもの（zip の中身。blender_manifest.toml がここにある）
  __init__.py             bl_info と register/unregister。bpy は関数の中でだけ import（純粋モジュールを Blender なしでテストするため）
  jsonc.py kinds.py config.py paths.py state.py legacy.py builtins.py   ← bpy を import しない（テストと tools から使う）
  runtime.py              読み込んだ設定・UI状態・ホットリロード・オペレーター探索（bpy を使う）
  ui.py                   パネル、メニュー、設定画面、macro_tab.run などの基盤オペレーター
  actions/                同梱の道具（オペレーター）。1ファイル = 1分野
  translations.py         日本語の UI 文字列（元の言語は英語）
  defaults/               初期の設定。MacroTab.json（本体）＋ header.en.txt / header.ja.txt（先頭の説明コメント。言語設定で選んで連結）
  AI_GUIDE.md / AI_GUIDE.ja.md   設定の書き方の英語版・日本語版（言語設定に応じて「AI用の説明をコピー」でユーザーの AI に渡る。内容は同じに保つ。tests が id・種類・コード例の数を照合する）
schemas/                  設定の JSON スキーマ（エディタの補完用。tests/test_defaults_and_schema.py がコードとのずれを検出）
tests/                    Blender なしの単体テスト（unittest）。tests/blender/ は実 Blender 用
tools/                    build.py（zip）、check_config.py、migrate_legacy.py、run_tests.ps1
```

## 守ること

- **外部の依存を足さない。** 標準ライブラリだけ。`dataclasses` / `logging` / `traceback` / `inspect` / `unittest` を拡張の中で使わない（`linecache.py` が無い Blender があり、import できない。`typing.NamedTuple` と `__slots__` を使う）。
- 設定ファイルの文字列を `eval` / `exec` しない。ボタンは `bpy.ops` のオペレーターだけ。`script` は `allow_scripts` のときだけ。
- Python 3.11（Blender 4.2〜4.5）と 3.13（5.x）の両方で動くこと。
- 拡張のフォルダには何も書かない（設定・状態は `paths.py` の場所へ）。
- オペレーターは `poll`・`report`・`bl_options={'REGISTER','UNDO'}` を付け、失敗は `{'CANCELLED'}` で返す。
- 画面の文言は英語を元にして、日本語は `translations.py`。自分で描く文字は `runtime.tr()`（言語設定は Blender とは別）を通し、`translate=False` を付けて描く（付けないと Blender が二重に翻訳する）。

## 新しいオペレーターを足す手順

1. `macro_tab/actions/<分野>.py` にクラスを作り、その `CLASSES` に入れる（`bl_idname` は `macro_tab.<名前>`）。
2. `macro_tab/builtins.py` の `BUILTIN_IDNAMES` に足す（Blender 側のテストが実クラスと一致するか確かめる）。
3. `defaults/MacroTab.json` にブロックを足す（`test_every_builtin_is_offered_in_defaults` が要求する）。`translations.py`（`TEXT_JA` と `DESCRIPTION_JA`）、`AI_GUIDE.md` と `AI_GUIDE.ja.md`、`README.md` の表にも書く。
4. `tests/blender/run_blender_tests.py` に実データでの動作テストを足す。

## 新しい種類（type）を足す手順

1. `macro_tab/kinds.py` に `KindSpec` と検査関数を足し、`KINDS` に入れる。
2. `macro_tab/ui.py` の `_draw_block` に描き方を足す。
3. `schemas/macro-tab.schema.json` の `definitions` と `items.oneOf` に足す（テストがずれを検出する）。
4. `AI_GUIDE.md` と `README.md` に書き方を足す。`tests/test_core.py` にテストを足す。

## 変更したら必ず

```powershell
cd tests; python -I -m unittest discover -s . -p "test_*.py"     # Blender なしの単体テスト
python tools\check_config.py                                     # 初期設定の検査
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Python python -Blender "<blender.exe>" [-Gui]
```

`CHANGELOG.md` に変更を書き、利用者に見える変更なら `blender_manifest.toml` と `__init__.py` の version を上げる（`tools/build.py` が2つの不一致を止める）。

## リリース

version と CHANGELOG を更新して main に push し、`v<version>` のタグを push すると `.github/workflows/release.yml` が zip を作って GitHub Releases に置く。
