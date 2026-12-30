#!/usr/bin/env bash
# Execute only on a research host with Java 21 JDK, Python 3.10+, curl and sha256sum.
# GovDocs1 may include malicious file formats. Only use byte reads; do not execute corpus members.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p raw deps corpora results build
fetch() { local url=$1 dest=$2 digest=$3
  if [ ! -f "$dest" ]; then curl -fL --retry 3 -o "$dest" "$url"; fi
  printf '%s  %s\n' "$digest" "$dest" | sha256sum -c -
}
base=https://digitalcorpora.s3.amazonaws.com/corpora/files/govdocs1/zipfiles
fetch "$base/641.zip" raw/govdocs-641.zip 10ccf51a3ee4f0cc40e311d40e1b19d0136cd86342d6d37b595c9bd3e1ce19e7
fetch "$base/638.zip" raw/govdocs-638.zip a9c56558367fdbd4385e8211df1b679b955d9f8b6c18de5c3ee5658f1fa090c7
fetch https://www.python.org/ftp/python/3.12.10/Python-3.12.10.tgz raw/Python-3.12.10.tgz 15d9c623abfd2165fe816ea1fb385d6ed8cf3c664661ab357f1782e3036a6dac
maven=https://repo.maven.apache.org/maven2/org/bouncycastle
fetch "$maven/bcpkix-jdk18on/1.83/bcpkix-jdk18on-1.83.jar" deps/bcpkix-jdk18on-1.83.jar d3c4c6b700c74ef8164bb15e549d939721b8f14fc0ff89fe19b220243bcfcbd8
fetch "$maven/bcprov-jdk18on/1.83/bcprov-jdk18on-1.83.jar" deps/bcprov-jdk18on-1.83.jar 82cf3a2af766c3bc874f6d36b9f20a8b99a8f09762dc776e8a227a45d8daaafb
fetch "$maven/bcutil-jdk18on/1.83/bcutil-jdk18on-1.83.jar" deps/bcutil-jdk18on-1.83.jar ee7d0eb4e74de70a735f7fb36b604dd5c6ad35720d50b914604db042114a0185
python prepare_corpus.py
javac -cp 'deps/*' -d build ERSBench.java
for c in govdocs-641 govdocs-638 cpython-3.12.10; do
  sizes=1,8,64,all
  if [ "$c" = cpython-3.12.10 ]; then sizes=8,64; fi
  java -Xmx2048m -cp 'build:deps/*' ERSBench "corpora/$c" "results/${c}_trace.csv" 1 0 "$sizes" 2> "results/${c}_trace.log"
done
python check_complete.py
OPENBLAS_NUM_THREADS=1 python analysis.py
python -m unittest test_analysis
