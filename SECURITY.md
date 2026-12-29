# Security

Please report vulnerabilities privately through GitHub: open the repository's **Security** tab and
choose **Report a vulnerability**. Do not open a public issue for them.

The latest version on `main` is the one that gets fixes.

The tool reads local files that you name and makes no network requests. `.npy` and `.npz` files are
loaded with pickling disabled, so they cannot run code. The compiled code processes array contents
directly, so out-of-bounds reads or crashes caused by a crafted input file are in scope.
