# F05-T24 built-image check (AC1)

The one-time check of plan decision 4, run on 2026-12-18 on the owner's machine (Docker 29.1.3), at commit
`c09a0519640a44d43903066302fb987a7bc06854`, the branch's last code commit. It downloaded only the public models,
with no key and no cost.

## Commands and output

1. `docker build -f infra/Dockerfile --target api -t zorzo-api-f05-t24:check .`: exit 0.
2. `sha256sum NOTICE` on the host:

   ```
   691829cbc660ca0d4f20f24298ba74ea453939e8c161b02b6233ddb78918ac60  NOTICE
   ```

3. `docker run --rm zorzo-api-f05-t24:check sh -c 'id -un; ls -la /app/models/guard; stat -c "%U %G %A"
   /app/models/guard/NOTICE; sha256sum /app/models/guard/NOTICE; grep -c "LLAMA 4 COMMUNITY LICENSE AGREEMENT"
   /app/models/guard/NOTICE'`:

   ```
   app
   total 36
   dr-xr-xr-x 1 root root 4096 Dec 18 22:19 .
   dr-xr-xr-x 1 root root 4096 Dec 18 22:19 ..
   dr-xr-xr-x 3 root root 4096 Dec 18 22:19 .locks
   -r--r--r-- 1 root root  191 Dec 18 22:19 CACHEDIR.TAG
   -r--r--r-- 1 root root 8509 Dec 18 21:54 NOTICE
   dr-xr-xr-x 4 root root 4096 Dec 18 22:20 blobs
   dr-xr-xr-x 5 root root 4096 Dec 18 22:19 models--gravitee-io--Llama-Prompt-Guard-2-86M-onnx
   root root -r--r--r--
   691829cbc660ca0d4f20f24298ba74ea453939e8c161b02b6233ddb78918ac60  /app/models/guard/NOTICE
   1
   ```

4. `docker image rm zorzo-api-f05-t24:check`: removed.

## Verdict: pass

| Check | Expected | Seen |
| --- | --- | --- |
| The image's user | `app` | `app` |
| Where `NOTICE` sits | beside `models--gravitee-io--Llama-Prompt-Guard-2-86M-onnx` | in `/app/models/guard`, beside it |
| Owner and mode | `root root -r--r--r--` | `root root -r--r--r--` |
| Readable by `app` | read as `app` | `sha256sum` and `grep` read it as `app` |
| Same as the repository's | the host's SHA-256 | `691829cb…ac60` on both |
| The agreement's title | counts 1 | 1 |
