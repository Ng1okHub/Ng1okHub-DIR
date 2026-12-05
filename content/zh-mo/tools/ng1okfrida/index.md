---
title: "ng1okfrida - 無痕Frida"
order: 3
---
# ng1okfrida - 無痕Frida


經過一段時間的更新迭代, 目前ng1okfrida的穩定性和隱蔽性都有了巨大的提升, 暫時未遇到被檢測的情況 (如果有檢測很強的樣本, 歡迎發給我測試!!!)

## 0x0 環境

ng1okfrida在以下環境的穩定性是最好的:
- frida版本：16.5.9
- frida-tools版本：13.6.0
- 內核版本：5.10
- Android版本: 13
- 測試手機：Pixel6
- Root環境：KernelSU

如果沒有上述環境, 最低要求是內核和Android版本滿足:
- 5.10 <= 內核版本 < 6.x
- 13 <= Android版本 <= 16


注：KernelSU可以安裝`KPatch-Next`模塊來使用KPM模塊。

源碼 & 二進制文件(Releases):
- 魔改Frida: https://github.com/Ng1okHub/ng1ok_frida16
- KPM模塊(wxshadow和yggdrasil): https://github.com/Ng1okHub/KernelPatchModules

## 0x1 新增API

1. 基於wxshadow實現了以下API，使用方式與原版一致。

- `Interceptor.wxshadow_attach`：對應`Interceptor.attach`
- `Interceptor.wxshadow_replace`：對應`Interceptor.replace`
- `Memory.wxshadowPatchCode`：對應`Memory.patchCode`
優點: 不限數量, 無痕
缺點: 對一些自修改的函數會失效, 以及一些包含同頁自讀指令的函數時, 會出現live lock問題 (這些情況出現得比較少, 即使遇到, 只需改用hwbp hook就可以). 另外就是wxshadow hook無法覆蓋子進程的情況(例如某些邏輯是在fork()出來的子進程裡調用的, wxshadow hook無法攔截, 可能需要結合frida的child gating機制來處理)

2. 基於硬件斷點實現了以下API，使用方式與原版一致:
- `Interceptor.hwbp_attach`：對應`Interceptor.attach`
- `Interceptor.hwbp_replace`：對應`Interceptor.replace`
優點: 能直接覆蓋子進程的情況, 不受指令限制, 任何函數理論上都能hook
缺點: 數量限制(大概6個), 存在一些已知的硬件斷點檢測(但暫時未在實際的APP上看到硬斷的檢測)

3. syscall 攔截:
```text
Interceptor.syscall_attach(syscallNr, cm[, options]);
Interceptor.syscall_replace(syscallNr, cm[, options]);
```
syscall hook詳細的使用說明: https://github.com/Ng1okHub/ng1ok_frida16/blob/develop/docs/syscall-hook-yggdrasil.md


**注意事項**:
- 部分入口指令無法安全 hook，安裝失敗時可換位置或換另一種方式。hwbp 也有可用斷點數量限制。
- wxshadow hook 所在頁若之後被其他程序改寫，整頁 hook 都可能失效；安裝成功後仍應確認目標實際命中。(像是dy會對自己的so進行inline hook, 此時用wxshadow hook可能會失效, 這是wxshadow架構的限制, 此時改用hwbp hook即可)
- 避免在同一頁混用 `wxshadow_attach`／`replace` 與手動 `wxshadowPatchCode`。


## 0x2 測試

### 樣本一：Appdome

用之前分析的Appdome樣本來測試，js hook腳本如下，沒有做任何bypass：

```jsx
function hook_call_constructors() {
    let get_soname = null;
    let call_constructors_addr = null;
    let hook_call_constructors_addr = true;

    let linker = null;
    if (Process.pointerSize == 4) {
        linker = Process.findModuleByName("linker");
    } else {
        linker = Process.findModuleByName("linker64");
    }

    let symbols = linker.enumerateSymbols();
    for (let index = 0; index < symbols.length; index++) {
        let symbol = symbols[index];
        if (symbol.name == "__dl__ZN6soinfo17call_constructorsEv") {
            call_constructors_addr = symbol.address;
        } else if (symbol.name == "__dl__ZNK6soinfo10get_sonameEv") {
            get_soname = new NativeFunction(symbol.address, "pointer", ["pointer"]);
        }
    }
    let flag1 = false, flag2 = false;

    if (hook_call_constructors_addr && call_constructors_addr && get_soname) {
        let h = Interceptor.wxshadow_attach(call_constructors_addr, {
            onEnter: function (args) {
                let soinfo = args[0];
                let soname = get_soname(soinfo).readCString();
                // console.log("soname: ", soname)
                if (soname && soname.indexOf("libloader.so") != -1) {
                    hook_init1("libloader.so");
                    flag1 = true;
                    if (flag1 && flag2) {
                        h.detach()
                    }
                }
                if (soname && soname.indexOf("8peQFPY8peRAVCWABhddi9W5QtKCqKuZAsUc0k9xOkoP69jApP") != -1) {
                    hook_init2("8peQFPY8peRAVCWABhddi9W5QtKCqKuZAsUc0k9xOkoP69jApP");
                    flag2 = true;
                    if (flag1 && flag2) {
                        h.detach()
                    }
                }
            },
            onLeave: function (retval) {

            }
        });
    }
}

let hooked1 = false;
function hook_init1(so_name) {
    if (hooked1) {
        return;
    }
    hooked1 = true;
    let base = Module.findBaseAddress(so_name)
    console.log(`${so_name} base: ${base}`)
    function hook_decrypt_str(base) {
        Interceptor.wxshadow_attach(base.add(0xA8AD4), {
            onEnter: function (args) {
                this.a0 = args[0];
                this.lr = this.context.lr.sub(base)
            },
            onLeave: function (retval) {
                console.log(`[decrypt_str] str: ${this.a0.readCString()} (lr: ${this.lr})`)
            }
        })
    }
    hook_decrypt_str(base);
}

let hooked2 = false;
function hook_init2(so_name) {
    if (hooked2) {
        return;
    }
    hooked2 = true;
    let base = Module.findBaseAddress(so_name)
    console.log(`${so_name} base: ${base}`)
    function hook_test(base) {
        Interceptor.wxshadow_attach(base.add(0x2DC11E8), {
            onLeave: function (retval) {
                retval.replace(1);
                console.log("[f_canMoveBalls] retval: ", (retval))
            }
        })
    }
    hook_test(base);
}
hook_call_constructors();
```

效果如下，隨便hook `libloader.so`和遊戲邏輯所在so，不會觸發檢測

![image.png](images/image.png)

### 樣本二：hunter

![image.png](images/image1.png)

### 樣本三：gcash

![image.png](images/image2.png)

## 0x3 更新記錄

- 優化卡死問題
- 解決Hunter的匿名內存檢測
- 解決了`libselinux.so`和`libandroid_runtime.so`的hook特徵
- 解決了pthread線程注入檢測
- 新增基於硬斷的無痕Hook
- 對高版本Android和內核做了一些兼容
