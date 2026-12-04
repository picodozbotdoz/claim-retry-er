# README.md  L1-12
# headline claim
# source: https://github.com/JetBrains-Hardware/llama.cpp/blob/77ca8d537bdba8ef3216596e7c84bdebed858b76/README.md#L1-L12

    1 | # llama.cpp fork: Inkling-2-Mini with 500k context on a 16 GiB GPU
    2 | 
    3 | This is the fork of [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) that contains a preview of JetBrains implementation of
    4 | the **two-tier KV-cache** -- our invention that enables 500K context for Inkling 2 Mini on 16 GB cards without sacrificing any quality or performance
    5 | This fork empowers Junie Local support for Inkling 2 Mini.
    6 | For a general overview of how all of that was achieved, please read our [blog post](https://blog.jetbrains.com/junie/2026/12/inkling-2-mini-junie-local/)
    7 | 
    8 | 
    9 | ## Running with 500k context
   10 | 
   11 | Full `llama-server` command for `-c 500000` (with vision):
   12 | 
