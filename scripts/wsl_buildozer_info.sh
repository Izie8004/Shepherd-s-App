#!/bin/bash
PY=/root/.local/share/uv/python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12
D=$($PY -c "import buildozer, os; print(os.path.dirname(buildozer.__file__))")
echo "BUILDOZER_DIR=$D"
grep -nE "extra_manifest|android\.api|android\.ndk|build_tools|presplash|icon\.|add_src|android\.archs|requirements|orientation|fullscreen|portrait|android\.minapi|android\.private_storage|android\.allow_backup|meta_data|android\.copy_libs|android\.no_compile_pyc|android\.release_artifact" "$D/default.spec" | head -80
echo "--- android.py options ---"
grep -nE "extra_manifest_application_arguments|extra_manifest_application_xml|build_tools_version|add_src|android\.add_src" "$D/targets/android.py" | head -30
