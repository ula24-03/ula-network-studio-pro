# ULA Network Studio Pro Android v1.0.0

![CI](https://github.com/ula24-03/ula-network-studio-pro/actions/workflows/ci.yml/badge.svg)
![Release](https://img.shields.io/github/v/release/ula24-03/ula-network-studio-pro)
![Downloads](https://img.shields.io/github/downloads/ula24-03/ula-network-studio-pro/total)
![Stars](https://img.shields.io/github/stars/ula24-03/ula-network-studio-pro)

[📥 Download Android APK](https://github.com/ula24-03/ula-network-studio-pro/releases/latest)


12 ekranli original mobil dizayn va oflayn ta'limiy tarmoq modeli.

## APK
Package: uz.ula.networkstudio.pro; minSdk 26; targetSdk 34.
APK ARM64 smartfonda ishlashga mo'ljallangan. Native .so ishlatilmagan — ABI ga bog'liq emas.
Android WebView orqali ichki HTML/CSS/JavaScript va tarmoq modelini ishlatadi.
Internet, storage, location yoki boshqa Android permission so'ramaydi.

## Ishlash tartibi
1. APK faylni telefonning fayl menejerida oching va odatiy o'rnatish amallarini bajaring.
2. Topologiya oynasida qurilmalarni qo'shing, kabel tanlab ikki qurilmani bosing.
3. Qurilmani tanlang va Sozlash tugmasini bosing. IP, subnet mask, gateway va VLAN ni sozlang.
4. Paket yuborish (pastdagi kub belgisi) orqali ICMP, ARP, DHCP, DNS, HTTP, TCP yoki UDP tanlang.
5. Realtime hodisalarni darhol hisoblaydi; Simulation rejimi qadam yoki Play bilan navbatni o'tkazadi.
6. Hodisalar / Event List orqali packet inspector'ni oching.
7. Switch Physical sahifasida portni bosib access VLAN ID bering.
8. Routerda ikkinchi IPv4/mask orqali ikki bevosita subnetni modelda ulang.
9. PC/server IP Configuration orqali statik yoki DHCP sozlang. Serverda DHCP/DNS/HTTP xizmatlari va pool boshqaruvi bor.
10. CLI da help kiriting. Qo'llab-quvvatlanadigan buyruqlar virtual model holatini o'zgartiradi.

JSON eksport bu versiyada matn ko'rinishida ochiladi va nusxalanadi. Saqlash Android WebView localStorage yordamida.

## Manba kodi
- app/src/main/assets/index.html — original UI va model integratsiyasi
- app/src/main/assets/engine.js — haqiqiy hisoblash va offline paket hodisalari modeli
- app/src/main/java/.../MainActivity.java — Android WebView wrapper
- app/src/main/AndroidManifest.xml — permission-free launcher
- tools/test_engine.cjs va tools/test_ui.cjs — testlar
- tools/build_apk.py — Android SDK bo'lmagan muhit uchun ushbu fixed Activity APK builder
- tools/verify_apk.py — APK v2 signature, ZIP CRC, manifest va DEX structure verifier

## Standart Android Studio build
Loyihani Android Studio'da oching, platform 35, JDK 17+ va Google Maven mavjud muhitda Gradle sync qiling. app debug APK build orqali Android SDK bilan kompilyatsiya qilinishi mumkin. Bu Gradle build mazkur muhitda bajarilmadi.

## Offline custom build
Python 3 + cryptography:
```
python tools/build_apk.py --out ula-network-studio.apk --key local-dev-signing.pem
python tools/verify_apk.py ula-network-studio.apk
node tools/test_engine.cjs
node tools/test_ui.cjs
```
Kalit mavjud bo'lmasa yangi RSA development key yaratiladi. Original APK'ning maxfiy imzolash kaliti source zip'ga qo'shilmagan. Shu APK'ni ustidan yangilash uchun o'sha imzo kaliti kerak.

## Model chegaralari
Bu real hardware yoki Cisco IOS nusxasi emas. IPv4, subnet, soddalashtirilgan VLAN/access port, ikki ulangan subnet orasida bitta router routing, ARP/ICMP/DHCP/DNS/TCP/UDP/HTTP model va cheklangan CLI mavjud. Paketlar xotirada hisoblanadi; to'liq wire-level protokol stack, RIP, OSPF, STP, NAT, real internet va real apparat konfiguratsiyasi mavjud emas. APK'ning tuzilishi va imzosi mahalliy verifier yordamida tekshirildi, Android qurilma yoki emulyatorda o'rnatib/ochib sinash imkoni bo'lmadi. Launcher default Android ikonkasidan foydalanadi. Build Android SDK'siz generatsiya qilingan.

## 📱 Interface Preview

### Portrait Mode

![Portrait](docs/screenshots/portrait.png)

### Landscape Mode

![Landscape](docs/screenshots/landscape.png)

## 📱 Interface Preview

### Portrait Mode

![Portrait](docs/screenshots/portrait.png)

### Landscape Mode

![Landscape](docs/screenshots/landscape.png)
