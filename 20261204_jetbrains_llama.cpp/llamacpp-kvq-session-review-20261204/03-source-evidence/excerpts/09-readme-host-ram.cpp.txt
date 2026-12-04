# README.md  L30-36
# host RAM requirement at 500K
# source: https://github.com/JetBrains-Hardware/llama.cpp/blob/77ca8d537bdba8ef3216596e7c84bdebed858b76/README.md#L30-L36

   30 | | DSpark drafter (`-md`) | [Ninnix96/Inkling-2-Mini-DSpark-GGUF: `Inkling-2-Mini-DSpark-333M.gguf`](https://huggingface.co/Ninnix96/Inkling-2-Mini-DSpark-GGUF/blob/main/Inkling-2-Mini-DSpark-333M.gguf) | 333,053,536 B |
   31 | | Vision projector (`-mm`, optional) | [unsloth/Inkling-2-Mini-GGUF: `mmproj-F16.gguf`](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/blob/main/mmproj-F16.gguf) | 639,348,160 B |
   32 | 
   33 | For text only, drop the `-mm mmproj-F16.gguf --mmproj-vram-swap --image-max-tokens 5184` line. Host RAM needed at 500k is about 13 GiB, so use a machine with 32 GB RAM.
   34 | 
   35 | ## CLI arguments
   36 | 
