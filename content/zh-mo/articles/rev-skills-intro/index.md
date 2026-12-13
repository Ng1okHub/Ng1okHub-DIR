# rev-skills介紹
[📖 繁中](readme.md)　|　[📖 简中](readme_cn.md)

> rev-skills倉庫：https://github.com/ngiokweng/rev-skills
>

## 設計理念

先說一下背景，我一開始使用AI逆向時，經常會遇到幾個問題：

1. **AI不清楚應該用什麼工具**。若提示詞中沒有說明，那麼AI不會知道分析Java層時可以用jadx / asc，而是直接去看smali；也不會知道分析native層時可以用ida，而是直接objdump / 看字節碼等等…
2. **AI不清楚私有工具的用法。**我實現的無痕Frida ( 記為`ng1okfrida` )新增了一些API，以往每次構建提示詞時都必須附帶`ng1okfrida`的用法，同時需要進行一些引導。( 這顯然過於麻煩了 )
3. **AI的分析結果太零碎且不持久**。例如在分析某個樣本時，通常涉及多個方面，例如脫殼、檢測分析、協議分析等等。不同任務分佈在不同的AI Session中( 通常不會在同一個session中一直分析 )，而在分析過程中，AI的分析產物會「肆無忌憚」地亂放，不僅人看得心煩，新session中的AI也不太容易理解這一堆東西。

`rev-skills`就是為了解決上述問題而生的，整體的架構如下：

- `ng1ok-rev`是統籌skill，根據任務自動分發適用的skill，並選用適當的工具來輔助分析。
- `ng1ok-rev-dynamic`中包含ng1okfrida的完整使用說明，以及指向的完整的ng1okfrida API文檔，當任務涉及 / 使用者指定需要「動調」時，AI會懂得怎麼使用`ng1okfrida`來進行動態分析。
- 每次分析完一個任務後，都會以規範化的結構將分析成果保存下來，保留證據和當前進度等，讓下次分析能快速對接，能共享分析成果 / 已驗證的腳本，不必每開一個新session就重複分析一次。

![ng1ok-rev-architecture.svg](ng1ok-rev-architecture.svg)
