# M-25f 実行環境

正式v7.0のReproduce.mdおよび正式基底 M24 の requirements.txt は Python 3.12.16、NumPy 2.3.5、pandas **2.2.3**、SciPy 1.17.0 を指定する。依頼書の pandas **2.2.5** と差があるため、固定ランナーの検査条件をそのまま適用した。2.2.5を使う対照は本環境の検証範囲に含まない。正式パッケージのバージョン一致と、OS・BLASまでの同一性は別の判定である。

素の一括取得はこの環境のHTTPS証明書チェーンで失敗。ローカル部分クローンからの通常のfetchはpromisor内の未実体オブジェクトを送れず失敗した。既存の固定コミットをGit alternatesで共有する取得用アダプターを使用し、正式Setupの依存検査と続く固定ランタイムの構築を通した。実行モデルと固定依存の索引は変更していない。ローカルGitの接続設定を使用した取得経路と、依存437点・Runtimeの実バイト検証は別の工程。

実行時はOMP・MKL・OpenBLASを各1スレッド、正式対照は最大8並列、別ルートの研究実行は最大7並列。M-25e原報告はPython 3.13、NumPy 2.5.3、pandas 3.0.5で2並列と記録する。パッケージ単独の寄与は、組み合わせごとの追加実行を要する。

## 実測

```text
Linux-6.18.64-x86_64-with-glibc2.41
3.12.16
2.3.5 2.2.3 1.17.0
Build Dependencies:
  blas:
    detection method: pkgconfig
    found: true
    include directory: /opt/_internal/cpython-3.12.12/lib/python3.12/site-packages/scipy_openblas64/include
    lib directory: /opt/_internal/cpython-3.12.12/lib/python3.12/site-packages/scipy_openblas64/lib
    name: scipy-openblas
    openblas configuration: OpenBLAS 0.3.30  USE64BITINT DYNAMIC_ARCH NO_AFFINITY
      Haswell MAX_THREADS=64
    pc file directory: /project/.openblas
    version: 0.3.30
  lapack:
    detection method: pkgconfig
    found: true
    include directory: /opt/_internal/cpython-3.12.12/lib/python3.12/site-packages/scipy_openblas64/include
    lib directory: /opt/_internal/cpython-3.12.12/lib/python3.12/site-packages/scipy_openblas64/lib
    name: scipy-openblas
    openblas configuration: OpenBLAS 0.3.30  USE64BITINT DYNAMIC_ARCH NO_AFFINITY
      Haswell MAX_THREADS=64
    pc file directory: /project/.openblas
    version: 0.3.30
Compilers:
  c:
    commands: cc
    linker: ld.bfd
    name: gcc
    version: 14.2.1
  c++:
    commands: c++
    linker: ld.bfd
    name: gcc
    version: 14.2.1
  cython:
    commands: cython
    linker: cython
    name: cython
    version: 3.2.1
Machine Information:
  build:
    cpu: x86_64
    endian: little
    family: x86_64
    system: linux
  host:
    cpu: x86_64
    endian: little
    family: x86_64
    system: linux
Python Information:
  path: /tmp/build-env-aw1mwcap/bin/python
  version: '3.12'
SIMD Extensions:
  baseline:
  - SSE
  - SSE2
  - SSE3
  found:
  - SSSE3
  - SSE41
  - POPCNT
  - SSE42
  - AVX
  - F16C
  - FMA3
  - AVX2
  - AVX512F
  - AVX512CD
  - AVX512_SKX
  - AVX512_CLX
  - AVX512_CNL
  - AVX512_ICL
  not found:
  - AVX512_KNL
  - AVX512_KNM
  - AVX512_SPR

```
