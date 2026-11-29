# Цепочка загрузки

```mermaid
flowchart TD
    A[Qualcomm ROM] --> B[Штатные XBL и ABL]
    B --> C[Android boot v4 с U-Boot payload]
    C --> D[U-Boot control DTB]
    D --> E[UFS LUN 0 и GPT ESP]
    E --> F[Проверка Image.gz и Linux DTB]
    F --> G[Linux kernel]
    G --> H[Текущий F2FS root без initramfs]
    G -. будущий профиль .-> I[Generic initramfs]
    I -. root PARTUUID и subvol .-> J[Gentoo Desktop или Mobile или Recovery]
```

Штатные ранние загрузчики не заменяются этим BSP. Linux DTB не является
control DT U-Boot. Android init_boot/vendor_boot/DTBO не нужны для mainline
root mount тем же способом, что для Android first-stage mount.
Текущее меню и граница будущих изменений — [BOOT_MENU](../bootloader/BOOT_MENU.md).
