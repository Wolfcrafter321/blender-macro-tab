# Macro Tab: 設定ファイルの書き方（AI アシスタント向けの手引き）

**ユーザーへの返答は日本語で行うこと。**

Macro Tab は、Blender の3Dビューポートのサイドバー（Nパネル、タブ「Macro Tab」）にボタンや設定を並べる拡張機能です。
**何が並ぶかは、設定ファイル `MacroTab.json` 1つだけで決まります。** 機能を足す・消すときは、このファイルを編集します。
アドオンのコードの変更も再インストールも要りません。保存すると1秒ほどでパネルに反映されます（反映されないときはパネルの再読み込みボタン）。

- ファイルの場所は、渡されたテキストの先頭行（「設定ファイル: ...」）にあります。既定は `~/.blender-macro-tab/MacroTab.json`。
- コメント（`//`、`/* */`）と末尾のカンマは書けます。
- パネルに赤や青のメッセージが出ていたら、それは書き間違いの案内です。名前の出ているブロックを直してください。
  壊れたブロックだけが外され、ほかのブロックは動き続けます。
- ユーザーが頼まない限り、既存のブロックは残し、既存の `id` は変えないこと。

## 全体の形

```jsonc
{
  "items": [
    // 1つの機能 = 1ブロック。足すときはブロックを足し、消すときはブロックごと消す。
    { "id": "unwrap", "type": "button", "label": "展開", "category": "UV",
      "operator": "uv.unwrap", "args": { "method": "ANGLE_BASED", "margin": 0.01 } },
    { "id": "snap", "type": "prop", "label": "スナップ", "path": "scene.tool_settings.use_snap" }
  ],
  "lists": [
    // プリセット: 表示するブロックを、この順番で並べる（パネル一番上のドロップダウンで選ぶ）。
    { "id": "modeling", "label": "モデリング", "items": ["unwrap", "snap"] }
  ]
}
```

## すべてのブロックに書けるキー

| キー | 意味 |
| --- | --- |
| `id` | 必須。ほかと重ならない名前。英数字と `_` `-` `.` |
| `type` | 必須。`button`、`prop`、`splitter`、`spacer` のどれか |
| `label` | ボタン／行に表示する文字。文字列、または `{ "en": "Unwrap", "ja": "展開" }`（Macro Tab の言語設定で選ばれる） |
| `description` | ツールチップ。`label` と同じ書き方。説明を省いたボタンには、オペレーター自身の説明が出る |
| `category` | グループ名。同じ `category` のブロックは、折りたためる1つの箱にまとまる。`"Rig/Constraints"` はグループの中のグループ |
| `enabled` | `false` にすると、消さずに隠せる |

## ブロックの種類

### `button`: Blender のオペレーターを実行する

```jsonc
{ "id": "seam", "type": "button", "label": "シームを付ける", "category": "UV",
  "operator": "mesh.mark_seam", "args": { "clear": false } }
```

- `operator`: オペレーターの `bl_idname`（`カテゴリ.名前`）。Blender のオペレーターなら何でも使える（`uv.unwrap`、`object.shade_smooth` など）。下の同梱のものも同じ。Blender のボタンのツールチップ（Python 表示）に idname が出る。
- `args`: キーワード引数。JSON の値だけ（`true`、数、文字列、数の配列）。列挙型の値は識別子の文字列、例 `"method": "ANGLE_BASED"`。
- `context`: `"EXEC_DEFAULT"`（既定）はそのまま実行。`"INVOKE_DEFAULT"` は、入力ダイアログを持つオペレーターでダイアログを開く。
- `icon`: Blender のアイコン名（例 `"TRASH"`）。
- `confirm`: 実行前に聞く確認文（文字列、または `{ "en", "ja" }`）。消す系のブロックに使う。
- いまの状況でオペレーターが実行できない間（モードが違う、何も選択していない）、ボタンは灰色になる。

Macro Tab に同梱のオペレーター:

| operator | 内容 |
| --- | --- |
| `macro_tab.set_deform` | `args: {"deform": true/false}`。アクティブなアーマチュアの全ボーンの Deform を ON/OFF |
| `macro_tab.clear_vertex_groups` | 選択メッシュの頂点グループをすべて削除 |
| `macro_tab.rename_mesh_data` | 選択メッシュのデータ名をオブジェクト名にそろえる |
| `macro_tab.bone_cubes` / `macro_tab.bone_spheres` | ボーンごとにキューブ／スフィアを作り、そのボーンの頂点グループにウェイト 1.0 |
| `macro_tab.add_copy_transforms` | ポーズモード: 選択ボーンに、`<名前> IK` / `<名前> FK` への Copy Transforms を追加 |
| `macro_tab.copy_armature_motion` | アーマチュアを2つ選択（アクティブが受け側）: 同名ボーンがもう一方に追従。`args: {"space": "POSE" か "LOCAL"}` |
| `macro_tab.child_of_by_name` | ポーズモード: もう一方の選択アーマチュアの同名ボーンへ Child Of |
| `macro_tab.clear_bone_constraints` | ボーンのコンストレイントを削除。`args: {"selected_only": true}` で選択ボーンだけ |
| `macro_tab.toggle_bone_constraints` | ボーンのコンストレイントのミュート／解除（選択ボーン、なければ全ボーン） |
| `macro_tab.bake_to_named_clip` | ポーズを名前付きの NLA クリップにベイク。`"context": "INVOKE_DEFAULT"` を付ける |

### `button` の `script`（初期は無効）

```jsonc
{ "id": "mine", "type": "button", "label": "自作スクリプト", "script": "~/blender/my_script.py" }
```

`.py` ファイルを実行します。ファイルはコンピューターへの全権限で動くため、ユーザーがアドオンのプリファレンスで
**Allow Script Blocks**（scriptブロックを許可）を入れたときだけ動きます。できるだけ `operator` のブロックにしてください。
`script` のブロックは、ユーザーが頼み、ファイルを指定したときだけ追加すること。

### `prop`: Blender の設定をパネルに表示する

```jsonc
{ "id": "transparent", "type": "prop", "label": "背景を透過", "path": "scene.render.film_transparent" }
```

- `path`: コンテキストから始まるドット区切りのデータパスで、最後が設定名（`scene`、`object`、`active_object`、`tool_settings` など）。
- 任意: `slider`、`toggle`、`expand`（true/false）、`icon`。
- Blender で設定を右クリック →「データパスをコピー」すると `render.film_transparent` のように取れる。前に `scene.` を付ける。

### `splitter`: 区切り線（`label` で小さな見出しも付けられる）

```jsonc
{ "id": "sep1", "type": "splitter", "label": "コンストレイント", "category": "Rig" }
```

### `spacer`: すき間。`size` は `"small"`、`"medium"`（既定）、`"large"`

```jsonc
{ "id": "gap1", "type": "spacer", "size": "small" }
```

## リスト

`lists` はプリセットです。1つのリストは `id`、`label`、`items`（表示したい順のブロック id）を持ちます。1つのブロックを複数のリストに入れられます。
ドロップダウンの先頭は、いつも「すべてのブロック」です。`items` に見つからない id があると、注意を表示して、その id を飛ばします。

## 終わる前の確認

1. すべての `id` が重なっておらず、`type` が4つのどれかで、`button` に `operator` か `script` のどちらか1つだけがある。
2. `operator` が実在する（Blender のオペレーターは `カテゴリ.名前`、小文字）。
3. JSON として正しい（コメントと末尾のカンマは可）。
4. パネルが自動で更新されなかったら、再読み込みボタンを押すようユーザーに伝える。
