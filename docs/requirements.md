# pyYMparser プロジェクト要件定義書

## 1. プロジェクト概要

### 1.1 目的
Yamaha YM2149/AY-3-8910サウンドチップ用の音楽ファイル（YMファイル）を解析し、レジスタダンプデータと各種メタデータを抽出するPythonライブラリを開発する。

### 1.2 背景
- YMファイルは、レトロコンピュータのチップチューン音楽を保存する標準フォーマット
- Leonard/OXYGENEがAYエミュレータ「StSound」のために設計したフォーマット
- 参照実装としてRust版が存在するが、Python実装は存在しない
- 本プロジェクトは仕様書に基づく「クリーンルーム」実装

### 1.3 スコープ

**含まれるもの:**
- YMファイルの読み込みと解析
- LHA圧縮の展開
- YM2!, YM3!, YM3b, YM4!, YM5!, YM6!フォーマットのサポート
- メタデータ（曲名、作者、コメント等）の抽出
- レジスタダンプデータのデインターリーブ処理
- 特殊エフェクト情報のデコード

**含まれないもの:**
- YMファイルの書き込み機能（将来的な拡張として検討）
- 音楽の再生機能（別途、再生エンジンが必要）
- GUIツール

### 1.4 システムアーキテクチャ概要

```mermaid
graph TB
    subgraph "入力層"
        YMF[YMファイル<br/>.ym/.lzh]
    end

    subgraph "処理層"
        LHA[LHA展開<br/>lhafile]
        VER[バージョン識別<br/>先頭4バイト]

        subgraph "バージョン別パーサー"
            P3[YM3パーサー]
            P3B[YM3bパーサー]
            P5[YM5パーサー]
            P6[YM6パーサー]
        end

        DINT[デインターリーブ<br/>アルゴリズム]
        FRAME[フレームオブジェクト<br/>生成]
    end

    subgraph "出力層"
        YMUS[YMMusic<br/>オブジェクト]
        META[メタデータ]
        FRAMES[フレームデータ]
        FX[特殊エフェクト]
    end

    YMF --> LHA
    LHA --> VER
    VER --> P3
    VER --> P3B
    VER --> P5
    VER --> P6

    P3 --> DINT
    P3B --> DINT
    P5 --> DINT
    P6 --> DINT

    DINT --> FRAME
    FRAME --> YMUS

    YMUS --> META
    YMUS --> FRAMES
    YMUS --> FX

    classDef input fill:#e3f2fd
    classDef process fill:#fff3e0
    classDef output fill:#e8f5e9

    class YMF input
    class LHA,VER,P3,P3B,P5,P6,DINT,FRAME process
    class YMUS,META,FRAMES,FX output
```

## 2. 機能要件

### 2.1 必須機能 (MUST)

#### F-001: ファイル読み込み
- **説明**: YMファイル（LHA圧縮済み、または非圧縮）をファイルパスから読み込む
- **入力**: ファイルパス（`str` または `pathlib.Path`）
- **出力**: `YMMusic`オブジェクト
- **エラー処理**: ファイルが存在しない場合は`FileNotFoundError`

#### F-002: LHA展開
- **説明**: LHA圧縮されたYMファイルを展開する
- **依存ライブラリ**: `lhafile`
- **エラー処理**: 展開失敗時は`LhaDecompressionError`をスロー

#### F-003: フォーマット識別
- **説明**: 展開後のデータから先頭4バイトを読み取り、YMフォーマットバージョンを判定
- **対応バージョン**: YM2!, YM3!, YM3b, YM4!, YM5!, YM6!
- **エラー処理**: 未知のバージョンの場合は`UnknownYMVersionError`

#### F-004: YM3フォーマット解析
- **ヘッダー**: 4バイト識別子 (`'YM3!'`)
- **フレーム構造**: 14バイト/フレーム（R0-R13）
- **データレイアウト**: インターリーブ形式
- **特殊処理**: R13が`0xFF`の場合、エンベロープ更新をスキップ

#### F-005: YM3bフォーマット解析
- **YM3の拡張**: YM3の全機能を含む
- **追加要素**: データ末尾に4バイトのループフレーム番号（DWORD、ビッグエンディアン）

#### F-006: YM5フォーマット解析
- **ヘッダー**: 拡張ヘッダー（メタデータ含む）
  - フォーマットID: `'YM5!'` (4バイト)
  - チェック文字列: `'LeOnArD!'` (8バイト)
  - フレーム数: DWORD (ビッグエンディアン)
  - 曲属性: DWORD (ビッグエンディアン)
  - デジドラムサンプル数: WORD (ビッグエンディアン)
  - 外部クロック周波数: DWORD (ビッグエンディアン)
  - プレイヤー周波数: WORD (ビッグエンディアン)
  - ループフレーム: DWORD (ビッグエンディアン)
  - 将来データサイズ: WORD (ビッグエンディアン)
- **メタデータ**: NULL終端文字列（曲名、作者名、コメント）
- **フレーム構造**: 16バイト/フレーム（R0-R15）
- **デジドラムサンプル**: サンプルデータの読み込みと管理

#### F-007: YM6フォーマット解析
- **YM5の拡張**: YM5の全機能を含む
- **特殊エフェクト**: ビット単位のデコード
  - SID Voice
  - DIGI-DRUM
  - Sinus SID
  - Sync Buzzer
- **エフェクトエンコーディング**:
  - R1/R3のビット6-7: エフェクトタイプ
  - R1/R3のビット4-5: 影響を受けるボイス
  - ボリュームレジスタにパラメータを格納

#### F-008: データデインターリーブ
- **説明**: インターリーブされたレジスタデータを時系列フレームに再構築
- **アルゴリズム**:
  1. ヘッダーから総フレーム数Nを取得
  2. 各レジスタiについて、N個の値を順次読み込み
  3. フレームjのレジスタiの値として格納
- **入力**: 生バイナリデータ、フレーム数、フレームサイズ
- **出力**: `List[YMFrame]`

**デインターリーブ処理の概念図:**

```mermaid
graph LR
    subgraph "インターリーブされた生データ"
        R0[R0: N個の値<br/>Frame0,1,2...N]
        R1[R1: N個の値<br/>Frame0,1,2...N]
        R2[R2: N個の値<br/>Frame0,1,2...N]
        RX[...<br/>R13まで]
    end

    subgraph "デインターリーブ後"
        F0[Frame 0<br/>R0,R1,R2...R13]
        F1[Frame 1<br/>R0,R1,R2...R13]
        F2[Frame 2<br/>R0,R1,R2...R13]
        FX[...<br/>Frame N]
    end

    R0 --> F0
    R0 --> F1
    R0 --> F2
    R0 --> FX

    R1 --> F0
    R1 --> F1
    R1 --> F2
    R1 --> FX

    R2 --> F0
    R2 --> F1
    R2 --> F2
    R2 --> FX

    RX --> F0
    RX --> F1
    RX --> F2
    RX --> FX

    classDef interleaved fill:#ffebee
    classDef deinterleaved fill:#e8f5e9

    class R0,R1,R2,RX interleaved
    class F0,F1,F2,FX deinterleaved
```

#### F-009: エンディアン変換
- **説明**: YM5/YM6の複数バイト整数をビッグエンディアンから変換
- **実装**: `struct.unpack`を使用、フォーマット文字列に`>`プレフィックス
- **対象**: WORD (2バイト), DWORD (4バイト)

#### F-010: 状態のシリアライズ
- **説明**: 解析結果を構造化されたPythonオブジェクトとして提供
- **データクラス**: `dataclasses`を使用
- **出力形式**: `YMMusic`, `YMFrame`, `YMHeader`オブジェクト

### 2.2 推奨機能 (SHOULD)

#### F-011: YM2フォーマット解析
- **説明**: YM2!フォーマットのサポート（DIGI-DRUMのみ）
- **優先度**: 中（他フォーマット実装後）

#### F-012: YM4フォーマット解析
- **説明**: YM4!フォーマットのサポート
- **YM5との差異**: 特殊エフェクトのエンコーディング方式
- **優先度**: 中

### 2.3 将来的な機能 (MAY)

#### F-013: YMファイル書き込み
- インターリーブ処理（逆方向）
- LHA圧縮
- ヘッダーのシリアライズ

#### F-014: MIX/YMTフォーマットサポート
- 仕様書に言及されている追加フォーマット

### 2.4 YMフォーマットの進化

```mermaid
timeline
    title YMフォーマットの歴史的進化
    section 初期
        YM2! : 基本的なレジスタダンプ
             : DIGI-DRUM（ボイスCのみ）
             : 40個の固定サンプル
    section 第1世代
        YM3! : 14バイト/フレーム
             : R13=0xFF特殊処理
        YM3b : YM3 + ループポイント
    section 第2世代
        YM4! : SID Voiceエフェクト
             : DIGI-DRUMエフェクト
    section 第3世代
        YM5! : 16バイト/フレーム
             : 拡張メタデータ
             : デジドラムサンプル
             : ビッグエンディアン
        YM6! : 4種類の特殊エフェクト
             : SID Voice/DIGI-DRUM
             : Sinus SID/Sync Buzzer
             : フレキシブルなエフェクト割り当て
```

## 3. 非機能要件

### 3.1 性能要件

#### NF-001: 解析速度
- **要件**: 1MBのYMファイルを5秒以内に解析
- **測定**: 代表的なYMファイルのベンチマーク

#### NF-002: メモリ効率
- **要件**: 入力ファイルサイズの5倍以内のメモリ使用量
- **理由**: 大量のフレームデータを保持する必要があるため

### 3.2 互換性要件

#### NF-003: Pythonバージョン
- **対応バージョン**: Python 3.8以降
- **理由**: `dataclasses`、型ヒント、`pathlib`の安定サポート

#### NF-004: プラットフォーム
- **対応OS**: Windows、macOS、Linux
- **制約**: `lhafile`のCコンパイラ依存性に注意

### 3.3 品質要件

#### NF-005: テストカバレッジ
- **要件**: コードカバレッジ85%以上
- **単体テスト**: 全ての主要関数
- **統合テスト**: 各フォーマットの実ファイル

#### NF-006: 型安全性
- **要件**: 全ての公開API、内部関数に型ヒントを付与
- **検証**: `mypy`による静的型チェックをパス

#### NF-007: エラーメッセージ
- **要件**: 全てのエラーに明確なメッセージとコンテキストを提供
- **例**: "Invalid YM file: expected 'YM5!' but got 'YM3!'"

### 3.4 保守性要件

#### NF-008: コード品質
- **スタイル**: PEP 8準拠
- **ツール**: `black`、`flake8`、`pylint`
- **複雑度**: 関数あたりの循環的複雑度10以下

#### NF-009: ドキュメント
- **要件**: 全ての公開API、クラス、重要な内部関数にdocstringを記述
- **フォーマット**: Google形式またはNumPy形式
- **言語**: 英語（コード内）、日本語対応可（ユーザー向けドキュメント）

## 4. データ構造仕様

### 4.1 クラス関係図

```mermaid
classDiagram
    class YMParser {
        +parse(file_path) YMMusic
        -_decompress_lha(path) bytes
        -_identify_version(data) str
        -_parse_header(data, version) tuple
        -_deinterleave_data(bytes, num_frames, frame_size) list
        -_create_frame_objects(data) list
    }

    class YMMusic {
        +str version
        +Optional~str~ song_name
        +Optional~str~ author_name
        +Optional~str~ comment
        +int attributes
        +int clock_hz
        +int frame_rate_hz
        +int loop_frame
        +List~YMFrame~ frames
        +Optional~bytes~ dd_samples
        +List~int~ dd_samples_ends
        +song_duration() Duration
        +frame_cycles() float
    }

    class YMFrame {
        +Tuple~int~ registers
        +r0() int
        +r1() int
        +r13() Optional~int~
        +envelope_shape() Optional~int~
        +get_special_effect(voice) tuple
    }

    class YMHeader {
        +str version
        +int num_frames
        +int attributes
        +int num_dd_samples
        +int clock_frequency
        +int frame_frequency
        +int loop_frame
    }

    class YMParserError {
        <<Exception>>
    }

    class LhaDecompressionError {
        <<Exception>>
    }

    class UnknownYMVersionError {
        <<Exception>>
    }

    class InvalidYMDataError {
        <<Exception>>
    }

    YMParser --> YMMusic : creates
    YMParser --> YMHeader : uses
    YMMusic *-- YMFrame : contains
    YMParser ..> YMParserError : raises
    YMParserError <|-- LhaDecompressionError
    YMParserError <|-- UnknownYMVersionError
    YMParserError <|-- InvalidYMDataError
```

### 4.2 公開クラス

#### `YMMusic`
```python
@dataclass
class YMMusic:
    """解析されたYM音楽ファイルの完全な表現"""
    version: str                    # YMバージョン（例: "YM5"）
    song_name: Optional[str]        # 曲名
    author_name: Optional[str]      # 作者名
    comment: Optional[str]          # コメント
    attributes: int                 # 曲属性（ビットフラグ）
    clock_hz: int                   # チップセットクロック周波数
    frame_rate_hz: int              # フレームレート
    loop_frame: int                 # ループ開始フレーム番号
    frames: List[YMFrame]           # フレームデータ
    dd_samples: Optional[bytes]     # デジドラムサンプルデータ
    dd_samples_ends: List[int]      # サンプル終了位置
```

#### `YMFrame`
```python
@dataclass
class YMFrame:
    """単一フレームのレジスタ状態"""
    registers: Tuple[int, ...]      # 14または16個のレジスタ値

    # プロパティ
    @property
    def r0(self) -> int: ...        # レジスタ0へのアクセス
    # ... r1-r15

    @property
    def envelope_shape(self) -> Optional[int]: ...  # R13が0xFFでない場合の値

    def get_special_effect(self, voice: str) -> Tuple[str, Dict]: ...
    # 特殊エフェクト情報のデコード
```

#### `YMHeader`
```python
@dataclass
class YMHeader:
    """フォーマット固有のヘッダー情報"""
    version: str
    num_frames: int
    attributes: int
    num_dd_samples: int
    clock_frequency: int
    frame_frequency: int
    loop_frame: int
    # ... その他のフィールド
```

### 4.2 内部クラス

#### `YMParser`
```python
class YMParser:
    """YMファイル解析のメインオーケストレーター"""

    def parse(self, file_path: Union[str, Path]) -> YMMusic:
        """YMファイルを解析"""

    def _decompress_lha(self, file_path: Path) -> bytes:
        """LHA展開"""

    def _identify_version(self, data: bytes) -> str:
        """バージョン識別"""

    def _parse_header(self, data: bytes, version: str) -> Tuple[YMHeader, int]:
        """ヘッダー解析（バージョン別にディスパッチ）"""

    def _deinterleave_data(
        self,
        raw_bytes: bytes,
        num_frames: int,
        frame_size: int
    ) -> List[List[int]]:
        """データデインターリーブ"""

    def _create_frame_objects(
        self,
        deinterleaved_data: List[List[int]]
    ) -> List[YMFrame]:
        """フレームオブジェクト生成"""
```

### 4.3 例外クラス

```python
class YMParserError(Exception):
    """基底例外クラス"""

class LhaDecompressionError(YMParserError):
    """LHA展開エラー"""

class UnknownYMVersionError(YMParserError):
    """未知のYMバージョン"""

class InvalidYMDataError(YMParserError):
    """不正なYMデータ"""

class CorruptedHeaderError(InvalidYMDataError):
    """破損したヘッダー"""

class InvalidFrameDataError(InvalidYMDataError):
    """不正なフレームデータ"""
```

## 5. API仕様

### 5.1 公開API

#### 関数: `parse`
```python
def parse(file_path: Union[str, Path]) -> YMMusic:
    """
    YMファイルを解析する

    Args:
        file_path: YMファイルへのパス

    Returns:
        YMMusic: 解析結果

    Raises:
        FileNotFoundError: ファイルが存在しない
        LhaDecompressionError: LHA展開失敗
        UnknownYMVersionError: 未知のフォーマット
        InvalidYMDataError: データ不整合
    """
```

#### クラス: `YMParser`
```python
class YMParser:
    """
    YMファイルパーサー

    Example:
        >>> parser = YMParser()
        >>> music = parser.parse("song.ym")
        >>> print(music.song_name)
        >>> for frame in music.frames:
        ...     print(frame.r0, frame.r1)
    """

    def __init__(self):
        """パーサーを初期化"""

    def parse(self, file_path: Union[str, Path]) -> YMMusic:
        """YMファイルを解析"""
```

### 5.2 使用例

```python
# 基本的な使用
from ym_parser import parse

music = parse("path/to/song.ym")
print(f"Title: {music.song_name}")
print(f"Author: {music.author_name}")
print(f"Frames: {len(music.frames)}")
print(f"Duration: {len(music.frames) / music.frame_rate_hz:.2f}s")

# フレームデータへのアクセス
for i, frame in enumerate(music.frames[:10]):
    print(f"Frame {i}: R0={frame.r0:02x}, R1={frame.r1:02x}")

# 特殊エフェクトのデコード（YM6）
if music.version == "YM6":
    frame = music.frames[0]
    effect_type, params = frame.get_special_effect("A")
    print(f"Voice A effect: {effect_type}, params: {params}")
```

## 6. 技術的制約

### 6.1 依存ライブラリ

#### 必須依存
- **lhafile**: LHA展開（C拡張、コンパイラ要）
- **Python標準ライブラリ**: `struct`, `dataclasses`, `pathlib`, `typing`, `enum`

#### 開発依存
- **pytest**: テストフレームワーク
- **mypy**: 静的型チェック
- **black**: コードフォーマッタ
- **flake8**: リンター

### 6.2 技術的課題

#### 課題1: lhafileの不確実性
- **問題**: `lhafile`のAPIドキュメントが不十分
- **対策**: `zipfile`互換を前提、防御的実装、エラーハンドリング強化

#### 課題2: 参照実装の制約
- **問題**: Rustコードを直接移植できない（クリーンルーム実装）
- **対策**: 仕様書ベースの実装、包括的テスト、Rust版との動作比較

#### 課題3: エンディアン処理
- **問題**: YM5/YM6はビッグエンディアン、ホストはリトルエンディアンの可能性
- **対策**: `struct.unpack`の`>`プレフィックスを常に使用

#### 課題4: デインターリーブの複雑性
- **問題**: 大量データの再配置、オフセット計算ミスの影響大
- **対策**: 単体テスト、小規模データでの検証、アサーション追加

## 7. 実装計画

### 7.1 実装フェーズのガントチャート

```mermaid
gantt
    title pyYMparser 実装スケジュール
    dateFormat  YYYY-MM-DD
    section 基盤
    プロジェクト構造作成    :p1, 2025-10-03, 1d
    依存関係確立           :p2, after p1, 1d
    データクラス実装        :p3, after p2, 1d
    例外クラス・LHA展開     :p4, after p3, 1d

    section YM3
    フォーマット識別        :y3_1, after p4, 1d
    YM3ヘッダー解析        :y3_2, after y3_1, 1d
    デインターリーブ実装    :y3_3, after y3_2, 1d
    統合テスト             :y3_4, after y3_3, 1d

    section YM3b
    ループポイント実装      :y3b_1, after y3_4, 1d

    section YM5
    拡張ヘッダー解析        :y5_1, after y3b_1, 2d
    NULL終端文字列         :y5_2, after y5_1, 1d
    16バイトフレーム対応    :y5_3, after y5_2, 1d
    統合テスト             :y5_4, after y5_3, 1d

    section YM6
    特殊エフェクト実装      :y6_1, after y5_4, 2d
    統合テスト             :y6_2, after y6_1, 1d

    section 仕上げ
    ドキュメント作成        :f1, after y6_2, 1d
    最適化・リファクタリング :f2, after f1, 2d
```

### 7.2 フェーズ詳細

#### フェーズ1: 基盤構築（2-3日）
- プロジェクト構造の作成（`pyproject.toml`、ディレクトリ構成）
- 依存関係の確立（`lhafile`のテスト）
- 基本データクラスの実装（`YMMusic`, `YMFrame`, `YMHeader`）
- 例外クラスの実装
- LHA展開ラッパーの実装とテスト

#### フェーズ2: YM3実装（2-3日）
- フォーマット識別機能
- YM3ヘッダー解析
- デインターリーブアルゴリズム実装
- フレームオブジェクト生成
- YM3ファイルでの統合テスト

#### フェーズ3: YM3b実装（1日）
- ループポイント読み込み
- YM3bファイルでの統合テスト

#### フェーズ4: YM5実装（3-4日）
- 拡張ヘッダー解析（ビッグエンディアン対応）
- NULL終端文字列の読み込み
- 16バイトフレーム対応
- デジドラムサンプルデータの処理
- YM5ファイルでの統合テスト

#### フェーズ5: YM6実装（2-3日）
- 特殊エフェクトデコード機能
- ビット単位の操作実装
- エフェクトタイプの列挙
- YM6ファイルでの統合テスト

#### フェーズ6: 仕上げ（2-3日）
- YM2/YM4サポート（オプション）
- ドキュメント作成
- パフォーマンス最適化
- コードリファクタリング
- 包括的テストスイートの完成

**総見積もり**: 12-17日

## 8. テスト戦略

### 8.1 テストピラミッド

```mermaid
graph TD
    subgraph "テストピラミッド"
        E2E[エンドツーエンドテスト<br/>実YMファイルの完全解析<br/>少数]
        INT[統合テスト<br/>パーサー全体のフロー<br/>中程度]
        UNIT[単体テスト<br/>個別関数・メソッド<br/>多数]
    end

    E2E --> INT
    INT --> UNIT

    style E2E fill:#ffcdd2
    style INT fill:#fff9c4
    style UNIT fill:#c8e6c9
```

### 8.2 テストカバレッジ目標

```mermaid
pie title テストカバレッジ目標（85%以上）
    "単体テスト" : 60
    "統合テスト" : 25
    "エッジケーステスト" : 15
```

### 8.3 テストファイルの準備
- 各フォーマット（YM2, YM3, YM3b, YM4, YM5, YM6）の実ファイルを収集
- 出典: https://bulba.untergrund.net/main_e.htm
- 最小サイズから大サイズまで多様なファイル

### 8.4 単体テスト

#### テストケース例
- `test_lha_decompression`: LHA展開の正常系・異常系
- `test_version_identification`: 各バージョンの識別
- `test_deinterleave_ym3`: YM3形式のデインターリーブ
- `test_deinterleave_ym5`: YM5形式のデインターリーブ
- `test_parse_ym3_header`: YM3ヘッダー解析
- `test_parse_ym5_header`: YM5ヘッダー解析（エンディアン）
- `test_null_terminated_strings`: NULL終端文字列の読み込み
- `test_special_effects_decoding`: YM6エフェクトデコード
- `test_r13_special_case`: R13=0xFFの処理

### 8.5 統合テスト

#### テストケース例
- `test_parse_real_ym3_file`: 実際のYM3ファイルの完全解析
- `test_parse_real_ym5_file`: 実際のYM5ファイルの完全解析
- `test_metadata_extraction`: メタデータの正確性検証
- `test_frame_count_consistency`: フレーム数の整合性
- `test_loop_frame_validity`: ループポイントの妥当性

### 8.6 比較テスト
- Rust実装の出力と比較（可能な場合）
- 既知の正しい値との比較（ドキュメント化されたテストケース）

### 8.7 エッジケーステスト
- 空のYMファイル
- 破損したLHAアーカイブ
- 不完全なヘッダー
- フレーム数とデータサイズの不一致
- 不正な文字エンコーディング

## 9. プロジェクト構成

```
pyYMparser/
├── pyproject.toml              # プロジェクト設定
├── README.md                   # ユーザー向けドキュメント
├── CLAUDE.md                   # 開発者向けガイダンス
├── requirements.md             # 本要件定義書
├── LICENSE                     # ライセンス
├── src/
│   └── ym_parser/
│       ├── __init__.py         # 公開APIエクスポート
│       ├── parser.py           # YMParserクラス
│       ├── models.py           # データクラス（YMMusic, YMFrame等）
│       ├── errors.py           # 例外クラス
│       ├── deinterleave.py     # デインターリーブアルゴリズム
│       ├── effects.py          # 特殊エフェクトデコード
│       └── constants.py        # 定数定義
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # pytestフィクスチャ
│   ├── test_lha.py             # LHA展開テスト
│   ├── test_deinterleave.py   # デインターリーブテスト
│   ├── test_ym3.py             # YM3パーサーテスト
│   ├── test_ym3b.py            # YM3bパーサーテスト
│   ├── test_ym5.py             # YM5パーサーテスト
│   ├── test_ym6.py             # YM6パーサーテスト
│   ├── test_effects.py         # エフェクトデコードテスト
│   └── fixtures/               # テストファイル
│       ├── sample.ym3
│       ├── sample.ym3b
│       ├── sample.ym5
│       └── sample.ym6
├── docs/                       # ドキュメント
│   ├── api.md                  # API仕様
│   ├── formats.md              # フォーマット詳細
│   └── examples.md             # 使用例
└── rust-ym-file-parser-0.1.0/  # Rust参照実装（参考）
```

## 10. リスク管理

### 10.1 リスクマトリックス

```mermaid
quadrantChart
    title リスク評価マトリックス
    x-axis 低確率 --> 高確率
    y-axis 低影響 --> 高影響
    quadrant-1 優先対応
    quadrant-2 監視
    quadrant-3 受容
    quadrant-4 軽減策実施
    lhafile依存性: [0.75, 0.85]
    仕様解釈の誤り: [0.5, 0.8]
    エンディアン処理: [0.5, 0.5]
    パフォーマンス: [0.3, 0.5]
```

### 10.2 リスク詳細

#### リスク1: lhafile依存性
- **確率**: 高
- **影響**: 高
- **対策**: 早期にlhafile統合をテスト、代替ライブラリの調査

#### リスク2: 仕様解釈の誤り
- **確率**: 中
- **影響**: 高
- **対策**: 包括的テスト、Rust実装との比較、実ファイルでの検証

#### リスク3: エンディアン処理の誤り
- **確率**: 中
- **影響**: 中
- **対策**: 単体テスト、既知の値との比較、複数環境でのテスト

#### リスク4: パフォーマンス問題
- **確率**: 低
- **影響**: 中
- **対策**: ベンチマーク測定、必要に応じて最適化

## 11. 成功基準

```mermaid
mindmap
  root((プロジェクト成功))
    機能完全性
      YM3対応
      YM3b対応
      YM5対応
      YM6対応
    品質保証
      テストカバレッジ85%+
      型安全性mypy合格
      コード品質flake8合格
    検証
      実ファイル10+個/形式
      Rust実装比較
    ドキュメント
      APIドキュメント
      チュートリアル
      使用例
    パフォーマンス
      解析速度基準達成
      メモリ効率基準達成
```

### 11.1 成功基準の詳細

1. **機能完全性**: YM3, YM3b, YM5, YM6の完全サポート
2. **テストカバレッジ**: 85%以上
3. **実ファイル検証**: 各フォーマット10個以上のファイルで正常動作
4. **ドキュメント**: 完全なAPIドキュメントとチュートリアル
5. **型安全性**: mypyチェックパス
6. **コード品質**: flake8チェックパス
7. **パフォーマンス**: NF-001の性能要件達成

## 12. 付録

### 12.1 参考資料
- YMフォーマット公式仕様: http://leonard.oxg.free.fr/ymformat.html
- Rust参照実装: https://github.com/royaltm/rust-ym-file-parser
- LHAフォーマット: https://en.wikipedia.org/wiki/LHA_(file_format)
- YMファイルアーカイブ: https://bulba.untergrund.net/main_e.htm

### 12.2 用語集
- **YM**: Yamaha Music、YM2149サウンドチップ用の音楽ファイルフォーマット
- **AY**: AY-3-8910、YM2149互換のサウンドチップ
- **PSG**: Programmable Sound Generator、プログラマブル音源
- **レジスタダンプ**: サウンドチップのレジスタ状態のスナップショット
- **インターリーブ**: データを交互配置する圧縮技術
- **デインターリーブ**: インターリーブされたデータを元の順序に戻す処理
- **LHA**: Lempel-Ziv-Huffman圧縮アルゴリズム
- **DIGI-DRUM**: デジタルドラムサンプル再生エフェクト
- **SID Voice**: C64 SIDチップ風のボイスエフェクト
- **フレーム**: 1/50秒（通常）のレジスタ状態
- **VBL**: Vertical Blank、垂直帰線期間、フレームの同義語

### 12.3 変更履歴
- 2025-10-02: 初版作成
