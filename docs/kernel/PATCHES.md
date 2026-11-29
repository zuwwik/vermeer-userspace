# Важные исправления

- 9ae5fecb0: корректный encoder drain acknowledgement с flags0. Без него последующий
  START после EOS получал EBUSY; настоящие HFI ошибки остаются обработанными.
- f799d3743: Iris IRQF_ONESHOT, баланс watchdog IRQ disable и powered guard под
  mutex, чтобы queued IRQ thread не читал выключенное MMIO. Адаптация upstream
  Qualcomm v3 patches2/3, Vishnu Reddy,20.11.2026.
- Стабильная ветка также содержит board/camera/fingerprint/display изменения;
  не пытайтесь получить Vermeer поддержкой только двух перечисленных патчей
  поверх произвольного mainline release. Используйте полный pin.

Оригинальные письма автора: [IRQ](https://lists.openwall.net/linux-kernel/2026/11/20/753),
[power guard](https://lists.openwall.net/linux-kernel/2026/11/20/755).
Найденная гонка — реальная ошибка кода. Пустой pstore не позволяет объявить её
доказанной единственной причиной прошлого полного зависания телефона.
Патчи уже входят в pin; повторно применять их из patches/ не надо.
