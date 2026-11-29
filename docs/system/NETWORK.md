# Сеть Linux и Waydroid

Интернет телефона — Wi-Fi; сотовые службы для личного аппарата не нужны.
NetworkManager управляет uplink/DNS штатно. Waydroid добавляет bridge/DHCP/NAT;
его forwarding обязан пройти **существующие** host firewall chains.

```sh
ip address
ip route
nft list ruleset
waydroid status
```

В эталоне inet filter имел DROP policy. Добавлены только DHCP/DNS с waydroid0,
forward bridge→uplink и established return, Waydroid NAT оставлен. Файл
vermeer-userspace/waydroid/52_waydroid.nft рассчитан на конкретные имена chains
и subnet эталона; перед применением в Gentoo адаптируйте существующий ruleset.
Не flush и не ставьте второй DHCP server. IPv6 проверяйте отдельно.

В Android policy routing требует multiple tables/FIB rules и mark/owner kernel
options. Успех DHCP и root ping недостаточен: проверены HTTPS app UID и validated
network. Не сохраняйте пароли Wi-Fi или MAC/адреса в публичном manifest.
