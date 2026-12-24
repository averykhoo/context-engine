---
type: Words
id: SAID-39
title: Are the session open and close logs worth their extra commits, or is there a better structure
actor: owner
date: 2026-12-24
body_sha: sha256:714e61d2cdfad4d4130ffd46e3b85dc87d2ad78bc256396dbe240f06b1489796
---

Meanwhile do you think there's a benefit to all the context engine open and close logs? It seems to be making a lot of extra commits I don't really think we need, should we decouple it from git commits? Or do we need the session open and close logs at all? It is somewhat helpful but maybe there are better ways to structure it? Or with the plugin should we handle the workflow in the plugin and not need the session traces? Or are these traces helpful somehow?
