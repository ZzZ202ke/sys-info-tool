# sys-info-tool

Console utility that collects hardware info: CPU, RAM, disks, GPU and network.
Tested on Windows 10 and Ubuntu; haven't run it on macOS.

![sys-info-tool](screenshot.png)

## Run

    git clone https://github.com/ZzZ202ke/sys-info-tool
    cd sys-info-tool
    pip install -r requirements.txt
    python system_info.py

Pick a number, `0` to exit. After each section it waits for Enter so the output
doesn't scroll away.

On Linux you also need `lsblk` and `lspci`:

    sudo apt install util-linux pciutils

Without them the disk and GPU sections just say the tool is missing. Everything
else keeps working.

## How it works

Cores, frequency, load, memory and partitions come from `psutil`. CPU model and
cache come from `py-cpuinfo`. Whatever is missing on Windows is pulled from WMI.

Two spots needed workarounds:

- **Cache.** On Windows `py-cpuinfo` often returns `None` instead of the L3 size.
  When the value is missing I take it from `Win32_Processor.L3CacheSize` — that one
  is in kilobytes, hence the `* 1024`.
- **VRAM.** `AdapterRAM` in WMI is 32-bit and lies on cards with 4 GB or more.
  Instead of printing a wrong number the tool reports that the card has 4 GB or more.

On Linux there is no WMI, so `lsblk` and `lspci` are called through `subprocess.run`
with a 5 second timeout — otherwise the program could hang if a tool stops responding.

## What it shows

- CPU: model, physical and logical cores, frequency, L2/L3, load;
- RAM: total, used, percent, page file;
- disks: partitions, size, free space, drive models;
- GPU: model, VRAM, color depth;
- network: hostname, interfaces, IPv4 addresses.

## License

MIT.
