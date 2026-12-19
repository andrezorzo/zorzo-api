# F05-T26 built-image check (AC1)

The one-time check of plan decision 7, run on 2026-12-19 on the owner's machine (Docker 29.1.3), at commit
`881e8016f60cf48ca7fadea228b481863a4c0daf`, the branch's last code commit. It downloaded only the pinned gitleaks
tarball and Debian's packages, with no key and no cost. F05-T04 hasn't merged, so there is no `backup` target, and
`api` is not built (decision 7).

## Commands and output

1. `docker build -f infra/Dockerfile --target <t> -t zorzo-api-f05-t26:<t> .` for `dashboard`, then `ingest`, each
   after the previous one ended: both exit 0.
2. `sha256sum NOTICE` on the host:

   ```
   e0cb47c9bede7b4ef66271f4f3f00e2ed0c0039d695b0e2034f085bd091f5838  NOTICE
   ```

3. For every image, `docker run --rm zorzo-api-f05-t26:<t> sh -c 'id -un; ls -la /usr/local/bin; command -v uv
   uvx || echo "no uv"; ls /usr/local/lib/python3.13/LICENSE.txt; python -c "import rag_core"; sha256sum
   /app/NOTICE'` (stderr captured too; `import rag_core` printed nothing, so it imported):

   ```
   == dashboard
   app
   /usr/local/bin: idle, idle3, idle3.13, pip, pip3, pip3.13, pydoc, pydoc3, pydoc3.13, python, python-config,
     python3, python3-config, python3.13, python3.13-config (all root root)
   no uv
   /usr/local/lib/python3.13/LICENSE.txt
   e0cb47c9bede7b4ef66271f4f3f00e2ed0c0039d695b0e2034f085bd091f5838  /app/NOTICE
   == ingest
   app
   /usr/local/bin: the same entries, plus
     -rwxr-xr-x 1 root root 21958840 Mar 21  2026 gitleaks
   no uv
   /usr/local/lib/python3.13/LICENSE.txt
   e0cb47c9bede7b4ef66271f4f3f00e2ed0c0039d695b0e2034f085bd091f5838  /app/NOTICE
   ```

4. For `ingest` also, `docker run --rm zorzo-api-f05-t26:ingest sh -c 'stat -c "%U %G %A %n"
   /usr/local/share/doc/gitleaks/LICENSE /usr/local/bin/gitleaks; sha256sum /usr/local/share/doc/gitleaks/LICENSE;
   gitleaks version'`:

   ```
   root root -r--r--r-- /usr/local/share/doc/gitleaks/LICENSE
   root root -rwxr-xr-x /usr/local/bin/gitleaks
   e3884b252b3bfc045e55be43a34d1e80da070bc6f804ac95bf4660e97d62ebc6  /usr/local/share/doc/gitleaks/LICENSE
   8.30.1
   ```

5. `docker image rm zorzo-api-f05-t26:dashboard zorzo-api-f05-t26:ingest`: both removed.

## Verdict

Pass. Both images run as `app`; `/usr/local/bin` holds only CPython's and pip's entries, plus `gitleaks` in
`ingest`; neither carries `uv` or `uvx`; CPython's `LICENSE.txt` is there; `rag_core` imports; `/app/NOTICE` has
the host's hash. In `ingest`, the gitleaks `LICENSE` is root-owned, read-only, with the expected hash, the binary is
now root-owned (was uid 501), and `gitleaks version` prints 8.30.1.
