import platform
import socket
import subprocess

from cpuinfo import get_cpu_info
import psutil

if platform.system() == "Windows":
    import wmi
else:
    wmi = None


def format_cache(value):
    """Байты → КБ/МБ: py-cpuinfo отдаёт размер кэша в байтах."""
    if not isinstance(value, int) or value <= 0:
        return "не определено"
    if value >= 1024**2:
        return f"{value / 1024**2:.1f} МБ"
    return f"{value / 1024:.0f} КБ"


def cpu_info():
    print("\n--- Информация о процессоре ---")
    cpu_details = get_cpu_info()
    print(f"Модель: {cpu_details.get('brand_raw', platform.processor())}")
    print(f"Физические ядра: {psutil.cpu_count(logical=False)}")
    print(f"Логические ядра: {psutil.cpu_count(logical=True)}")

    freq = psutil.cpu_freq()
    if freq:
        print(f"Текущая частота: {freq.current:.2f} МГц")

    wmi_cpu = None
    if wmi is not None:
        try:
            wmi_cpu = wmi.WMI().Win32_Processor()[0]
        except Exception:
            pass

    for level, key in (("L2", "l2_cache_size"), ("L3", "l3_cache_size")):
        size = cpu_details.get(key)
        if not size and wmi_cpu is not None:
            # py-cpuinfo на Windows часто не знает кэш, WMI отдаёт килобайты
            size_kb = getattr(wmi_cpu, f"{level}CacheSize", 0)
            size = int(size_kb) * 1024 if size_kb else 0
        print(f"Кэш {level}: {format_cache(size)}")

    print(f"Нагрузка: {psutil.cpu_percent(interval=0.5)}%")


def ram_info():
    print("\n--- Информация о памяти ---")
    ram = psutil.virtual_memory()
    print(f"Объем ОЗУ: {ram.total / (1024**3):.2f} ГБ")
    print(f"Использовано ОЗУ: {ram.used / (1024**3):.2f} ГБ ({ram.percent}%)")

    swap = psutil.swap_memory()
    if swap.total:
        print(
            f"Файл подкачки: {swap.used / (1024**3):.2f} "
            f"из {swap.total / (1024**3):.2f} ГБ ({swap.percent}%)"
        )


def disk_info():
    print("\n--- Информация о дисках ---")
    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            print(f"Раздел {partition.device} ({partition.fstype}):")
            print(f"  Общая емкость: {usage.total / (1024**3):.2f} ГБ")
            print(f"  Свободно: {usage.free / (1024**3):.2f} ГБ")
        except OSError:
            # CD-ROM без носителя и разделы без прав доступа
            continue

    if platform.system() == "Windows" and wmi:
        print("\nФизические устройства:")
        try:
            for disk in wmi.WMI().Win32_DiskDrive():
                print(f" Накопитель: {disk.Model} | Интерфейс: {disk.InterfaceType}")
        except Exception:
            print(" Не удалось получить данные WMI")
    else:
        print("\nФизические устройства:")
        try:
            result = subprocess.run(
                ["lsblk", "-d", "-e", "7", "-o", "MODEL,SIZE"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            print(result.stdout.strip())
        except (FileNotFoundError, subprocess.SubprocessError):
            print("Утилита lsblk недоступна.")


def videocard_info():
    print("\n--- Информация о видеокарте ---")
    if platform.system() == "Windows" and wmi:
        try:
            for video in wmi.WMI().Win32_VideoController():
                print(f"Модель видеокарты: {video.Name}")
                raw_ram = int(video.AdapterRAM or 0)
                if raw_ram >= 4095 * 1024**2:
                    # AdapterRAM — 32-битное поле, всё выше 4 ГБ обрезается
                    print("Объем видеопамяти: 4 ГБ и более (WMI не отдаёт точнее)")
                elif raw_ram > 0:
                    print(f"Объем видеопамяти: {raw_ram / 1024**2:.0f} МБ")
                else:
                    print("Объем видеопамяти: не определен")
                if getattr(video, "CurrentBitsPerPixel", None):
                    print(f"Глубина цвета: {video.CurrentBitsPerPixel} бит")
        except Exception:
            print(" Не удалось получить данные WMI")
    else:
        try:
            output = subprocess.run(
                ["lspci"], capture_output=True, text=True, timeout=5, check=False
            ).stdout
            for line in output.split("\n"):
                if "vga" in line.lower() or "3d" in line.lower():
                    print(line.strip())
        except (FileNotFoundError, subprocess.SubprocessError):
            print("Утилита lspci недоступна.")


def network_info():
    print("\n--- Сетевая информация ---")
    print(f"Имя компьютера: {socket.gethostname()}")
    for interface_name, addresses in psutil.net_if_addrs().items():
        for addr in addresses:
            if addr.family == socket.AF_INET:
                print(f"Интерфейс: {interface_name} -> IP-адрес: {addr.address}")


def info_print():
    print("\n" + "=" * 30)
    print("1. Показать информацию о процессоре.")
    print("2. Показать информацию о памяти.")
    print("3. Показать информацию о дисках.")
    print("4. Показать информацию о видеокарте.")
    print("5. Показать сетевую информацию.")
    print("0. Выход.")
    print("=" * 30)


def main():
    info_print()
    while True:
        try:
            inp = input("Введите число: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход из программы... :( ")
            break

        if inp == "1":
            cpu_info()
        elif inp == "2":
            ram_info()
        elif inp == "3":
            disk_info()
        elif inp == "4":
            videocard_info()
        elif inp == "5":
            network_info()
        elif inp == "0":
            print("Выход из программы... :( ")
            break
        else:
            print("Неверный ввод")
            info_print()
            continue

        input("\nНажмите Enter для продолжения...")
        info_print()


if __name__ == "__main__":
    main()
