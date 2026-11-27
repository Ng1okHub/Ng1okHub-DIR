# ng1okfrida - 无痕Frida

[📖 繁中](readme.md)　|　[📖 简中](readme_cn.md)

经过一段时间的更新迭代, 目前ng1okfrida的稳定性和隐蔽性都有了巨大的提升, 暂时未遇到被检测的情况 (如果有检测很强的样本, 欢迎发给我测试!!!)

## 0x0 环境

ng1okfrida在以下环境的稳定性是最好的:
- frida版本：16.5.9
- frida-tools版本：13.6.0
- 内核版本：5.10
- Android版本: 13
- 测试手机：Pixel6
- Root环境：KernelSU

如果没有上述环境, 最低要求是内核和Android版本满足:
- 5.10 <= 内核版本 < 6.x
- 13 <= Android版本 <= 16


注：KernelSU可以安装`KPatch-Next`模块来使用KPM模块。

源码 & 二进制文件(Releases):
- 魔改Frida: https://github.com/Ng1okHub/ng1ok_frida16
- KPM模块(wxshadow和yggdrasil): https://github.com/Ng1okHub/KernelPatchModules

## 0x1 新增API

1. 基于wxshadow实现了以下API，使用方式与原版一致。

- `Interceptor.wxshadow_attach`：对应`Interceptor.attach`
- `Interceptor.wxshadow_replace`：对应`Interceptor.replace`
- `Memory.wxshadowPatchCode`：对应`Memory.patchCode`
优点: 不限数量, 无痕
缺点: 对一些自修改的函数会失效, 以及一些包含同页自读指令的函数时, 会出现live lock问题 (这些情况出现得比较少, 即使遇到, 只需改用hwbp hook就可以). 另外就是wxshadow hook无法覆盖子进程的情况(例如某些逻辑是在fork()出来的子进程里调用的, wxshadow hook无法拦截, 可能需要结合frida的child gating机制来处理)

2. 基于硬件断点实现了以下API，使用方式与原版一致:
- `Interceptor.hwbp_attach`：对应`Interceptor.attach`
- `Interceptor.hwbp_replace`：对应`Interceptor.replace`
优点: 能直接覆盖子进程的情况, 不受指令限制, 任何函数理论上都能hook
缺点: 数量限制(大概6个), 存在一些已知的硬件断点检测(但暂时未在实际的APP上看到硬断的检测)

3. syscall 拦截:
```text
Interceptor.syscall_attach(syscallNr, cm[, options]);
Interceptor.syscall_replace(syscallNr, cm[, options]);
```
syscall hook详细的使用说明: https://github.com/Ng1okHub/ng1ok_frida16/blob/develop/docs/syscall-hook-yggdrasil.md


**注意事项**:
- 部分入口指令无法安全 hook，安装失败时可换位置或换另一种方式。hwbp 也有可用断点数量限制。
- wxshadow hook 所在页若之后被其他程序改写，整页 hook 都可能失效；安装成功后仍应确认目标实际命中。(像是dy会对自己的so进行inline hook, 此时用wxshadow hook可能会失效, 这是wxshadow架构的限制, 此时改用hwbp hook即可)
- 避免在同一页混用 `wxshadow_attach`／`replace` 与手动 `wxshadowPatchCode`。


## 0x2 测试

### 样本一：Appdome

用之前分析的Appdome样本来测试，js hook脚本如下，没有做任何bypass：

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

效果如下，随便hook `libloader.so`和游戏逻辑所在so，不会触发检测

![image.png](images/image.png)

### 样本二：hunter

![image.png](images/image1.png)

### 样本三：gcash

![image.png](images/image2.png)

## 0x3 更新记录

- 优化卡死问题
- 解决Hunter的匿名内存检测
- 解决了`libselinux.so`和`libandroid_runtime.so`的hook特征
- 解决了pthread线程注入检测
- 新增基于硬断的无痕Hook
- 对高版本Android和内核做了一些兼容
