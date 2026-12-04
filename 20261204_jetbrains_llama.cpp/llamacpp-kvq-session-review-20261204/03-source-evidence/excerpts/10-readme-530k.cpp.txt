# README.md  L80-90
# the 530K / RTX 5070 Ti statement
# source: https://github.com/JetBrains-Hardware/llama.cpp/blob/77ca8d537bdba8ef3216596e7c84bdebed858b76/README.md#L80-L90

   80 | Support for other platforms simply hasn't been implemented yet.
   81 | 
   82 | ### Is the 500K figure just marketing?
   83 | 
   84 | Only a little. We stopped optimizing once we achieved a 500K context window (or 530K to be precise) on an RTX 5070 Ti.
   85 | But some parts are still not optimized, so it may be possible to gain another 100K–200K tokens of context.
   86 | 
   87 | ## Authors
   88 | 
   89 | - Author of the general idea: [Stanislav Erokhin](https://x.com/erokhins) @ JetBrains
   90 | - Materialize the idea into reality: [Stanislav Erokhin](https://x.com/erokhins) and [Vladimir Sotnikov](https://x.com/Vvsotnikov) @ JetBrains
