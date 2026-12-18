# F05-T25 built-image check (AC1)

The one-time check of plan decision 7, run on 2026-12-18 on the owner's machine (Docker 29.1.3), at commit
`04e9d859f5fece19af4d1ac63849e5592831e689`, the branch's last code commit. It downloaded only the public models
and the pinned gitleaks tarball, with no key and no cost. F05-T04 hasn't merged, so there is no `backup` target.

## Commands and output

1. `docker build -f infra/Dockerfile --target <t> -t zorzo-api-f05-t25:<t> .` for `dashboard`, then `ingest`,
   then `api`, each after the previous one ended: all three exit 0.
2. `sha256sum NOTICE LICENSES/Apache-2.0.txt` on the host:

   ```
   3856eae4c63128af28129534e0897cfc7e7323b47e93a42d99c73905ec0f7dca  NOTICE
   cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30  LICENSES/Apache-2.0.txt
   ```

3. For every image, `docker run --rm zorzo-api-f05-t25:<t> sh -c 'id -un; stat -c "%U %G %A" /app/NOTICE;
   sha256sum /app/NOTICE; ls /app/.venv/lib/python3*/site-packages/fast_langdetect/resources'`, and for `api`
   also `docker run --rm zorzo-api-f05-t25:api sh -c 'ls -la /app/models/rerank; stat -c "%U %G %A"
   /app/models/rerank/LICENSE; sha256sum /app/models/rerank/LICENSE /app/models/guard/NOTICE'` ("api extra"):

   ```
   == dashboard
   app
   root root -r--r--r--
   3856eae4c63128af28129534e0897cfc7e7323b47e93a42d99c73905ec0f7dca  /app/NOTICE
   NOTICE.MD
   lid.176.ftz
   == ingest
   app
   root root -r--r--r--
   3856eae4c63128af28129534e0897cfc7e7323b47e93a42d99c73905ec0f7dca  /app/NOTICE
   NOTICE.MD
   lid.176.ftz
   == api
   app
   root root -r--r--r--
   3856eae4c63128af28129534e0897cfc7e7323b47e93a42d99c73905ec0f7dca  /app/NOTICE
   NOTICE.MD
   lid.176.ftz
   == api extra
   total 36
   dr-xr-xr-x 1 root root  4096 Dec 18 22:57 .
   dr-xr-xr-x 1 root root  4096 Dec 18 22:57 ..
   dr-xr-xr-x 3 root root  4096 Dec 18 22:57 .locks
   -r--r--r-- 1 root root   191 Dec 18 22:57 CACHEDIR.TAG
   -r--r--r-- 1 root root 11358 Dec 18 22:51 LICENSE
   dr-xr-xr-x 4 root root  4096 Dec 18 22:57 blobs
   dr-xr-xr-x 5 root root  4096 Dec 18 22:57 models--cross-encoder--mmarco-mMiniLMv2-L12-H384-v1
   root root -r--r--r--
   cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30  /app/models/rerank/LICENSE
   3856eae4c63128af28129534e0897cfc7e7323b47e93a42d99c73905ec0f7dca  /app/models/guard/NOTICE
   ```

4. `docker image rm` of the three tags: removed.

## Verdict: pass

| Check | Expected | Seen |
| --- | --- | --- |
| The images' user | `app` | `app` in all three |
| `/app/NOTICE` owner and mode | `root root -r--r--r--` | the same in all three |
| `/app/NOTICE` content | the host's `NOTICE` hash | `3856eae4…7dca` in all three |
| fastText model and its notice | `lid.176.ftz` and `NOTICE.MD` listed | listed in all three |
| Rerank `LICENSE` place | beside `models--cross-encoder--mmarco-mMiniLMv2-L12-H384-v1` | in `/app/models/rerank`, beside it |
| Rerank `LICENSE` owner and mode | `root root -r--r--r--` | `root root -r--r--r--` |
| Rerank `LICENSE` content | `cfc7749b…3d30` | `cfc7749b…3d30` |
| Guard `NOTICE` (F05-T24) | the host's `NOTICE` hash | `3856eae4…7dca` |
