set -u
echo "## os"; grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release
echo "## python"; python --version 2>&1; command -v python crc fimo fasta-get-markov
echo "## pip freeze"; pip freeze 2>/dev/null
echo "## numpy networkx decorator"; python -c 'import numpy, networkx, decorator; print(numpy.__version__, networkx.__version__, decorator.__version__)'
echo "## meme"; fimo --version; echo "bin $(ls /opt/meme/bin | wc -l), libexec $(ls /opt/meme/libexec/meme-5.5.9 | wc -l)"
echo "## crc --help sha256"; crc --help | sha256sum | cut -c1-64
echo "## crc package files"; d=$(python -c 'import crc, os; print(os.path.dirname(crc.__file__))'); echo "$d"
(cd "$d" && find . -type f -name '*.py' | LC_ALL=C sort | xargs sha256sum)
echo "## licence files"; ls -1 /usr/local/share/licenses/crc 2>/dev/null || echo none
echo "## dpkg packages"; dpkg-query -W -f '${Package}=${Version}\n' | LC_ALL=C sort
