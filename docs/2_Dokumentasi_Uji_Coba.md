# Dokumentasi Uji Coba
## Sistem Backup Otomatis Berbasis Linux dengan Cron

Penguji: Gabriel Maruli Malau (2607411038)
Tanggal uji: 18 November 2026
Alat yang digunakan: Ubuntu (VirtualBox), Python 3.14, git 2.53, cron 3.0pl1, python-crontab 3.4.0
Repositori GitHub: https://github.com/MKinanA/backup

## Langkah-langkah Uji Coba

### Langkah 1. Menyiapkan folder kerja dan mengunduh project

```
mkdir ProyekSO
cd ProyekSO
git clone https://github.com/MKinanA/backup.git
```

Yang terjadi: folder ProyekSO berhasil dibuat, tapi git clone gagal karena git belum terpasang di komputer. Git lalu dipasang dengan perintah:

```
sudo apt install git
git clone https://github.com/MKinanA/backup.git
cd backup
```

Yang terjadi: setelah git terpasang, clone berhasil dan folder backup muncul di dalam ProyekSO.

Hasil: berhasil setelah git dipasang.


### Langkah 2. Menginstal Python3

```
which python3
python3 -m venv venv
```

Yang terjadi: Python 3 ditemukan di /usr/bin/python3, tapi pembuatan venv gagal. Terminal memberi tahu kalau paket python3.14-venv perlu dipasang.

```
sudo apt install python3.14-venv
python3 -m venv venv
source venv/bin/activate
```

Yang terjadi: paket python3.14-venv berhasil dipasang, venv bisa dibuat tanpa error, dan setelah diaktifkan prompt terminal berubah menjadi diawali "(venv)" di depan nama user nya.

Hasil: berhasil setelah paket venv dipasang menggunakan sudo.

### Langkah 3. Menjalankan program untuk pertama kalinya

```
python3 -m backup create mybackup ~/Documents ~/Backups
```

Yang terjadi: program berhenti dan menampilkan error ModuleNotFoundError: No module named 'crontab'. Penyebabnya karena python-crontab belum dipasang di venv. lalu ini diatasi dengan:

```
pip install -r requirements.txt
```

Yang terjadi: mengunduh dan memasang python-crontab. Setelah perintah create dijalankan ulang, prosesnya berhasil dan muncul pesan bahwa "mybackup" sudah dibuat.

Hasil: berhasil setelah dependensi terpasang.

### Langkah 4. Menguji daftar list backupnya

```
python3 -m backup list
python3 -m backup validate mybackup
```

Yang terjadi: perintah list menampilkan satu baris, yaitu "mybackup", jadi backupnya sudah tersimpan. Perintah validate mengecek folder sumber (~/Documents) dan folder tujuan (~/Backups), lalu memberitahu bahwa mybackup tidak ada masalah.

Hasil: berhasil muncul.

### Langkah 5. Menguji backup secara manual

```
python3 -m backup run mybackup
```

Yang terjadi: program membaca isi folder Documents dan menampilkan nama file yang dimasukkan ke 1 folder zip. Setelah itu, folder zip backupannya tersimpan di /home/gabrielsigma/Backups dengan nama "mybackup 2026-11-18-15-24-12 03cc2d2a...9202.tar.gz". Nama tersebut terdiri dari nama foldernya, tanggal dan waktu backupnya, serta checksum sekitar 64 karakter. 

Hasil: berhasil. backupnya terbentuk dengan format nama yang benar.

### Langkah 6. Menguji pemeriksaan checksum dalam kondisi normal

```
python3 -m backup check mybackup
```

Yang terjadi: program menghitung ulang angka angka checksum tadi dari folder zip yang baru dibuat, lalu membandingkannya dengan checksum pada nama file. Hasilnya cocok, jadi folder zip backupnya ditandai OK. Ringkasannya menunjukkan 0 ketidakcocokan dari 1 arsip yang dikenali (dari total 1 file di folder), lalu ditutup dengan kata "Good."

Hasil: berhasil.

### Langkah 7. Menguji pemeriksaan checksum saat arsip tidak cocok

Untuk simulasi folder rusak, angka pada checksum di nama file ada yang sedikit diubah, dari 2 menjadi 3 misal. Setelah itu, perintah check dijalankan lagi:

```
python3 -m backup check mybackup
```

Yang terjadi: checksum yang dihitung dari isi file sudah tidak sama dengan checksum di nama file, sehingga folder backup ditandai "WARNING: CHECKSUM MISMATCH!". Ringkasannya menunjukkan 1 ketidakcocokan dari 1 folder backup yang dikenali dan menyarankan user untuk memeriksa folder tersebut.

Hasil: berhasil. Program benar-benar menghitung ulang isi file, bukan hanya membaca nama file, sehingga bisa mendeteksi ketidakcocokan.

### Langkah 8. Menyiapkan cron

```
sudo apt install cron
systemctl status cron
```

Yang terjadi: apt melaporkan bahwa cron sudah terpasang. Status menunjukkan cron aktif dan berjalan, sehingga sudah siap menjalankan jadwal.

Hasil: berhasil.

### Langkah 9. Menguji penjadwalan backup

```
python3 -m backup schedule mybackup
python3 -m backup schedule mybackup --set "* * * * *"
python3 -m backup schedule mybackup
```

Yang terjadi: perintah pertama menyatakan bahwa profil belum punya jadwal. Perintah kedua membuat cron job yang berjalan setiap menit dan menyatakan profil sudah dijadwalkan. Perintah ketiga membaca ulang crontab dan memastikan profil terjadwal dengan "* * * * *". 

(bintang pertama untuk menit, bintang kedua untuk jam, bintang ketiga untuk tanggal, bintang keempat untuk bulan, bintang kelima untuk hari dalam seminggu (0-6).)

Setelah ditunggu beberapa menit, backup berjalan otomatis sesuai jadwal. Setiap menit cron menjalankan backup dan pemeriksaan checksum. Jadi, setiap jadwal menghasilkan satu zip baru di folder Backups.

Jadwal kemudian dilepas dan dicek ulang:

```
python3 -m backup schedule mybackup --set delete
python3 -m backup schedule mybackup
```

Yang terjadi: perintah pertama menghapus cron job dan menyatakan jadwal sudah dilepas. Perintah kedua menyatakan profil kembali berstatus belum terjadwal, artinya backup otomatis sudah berhenti.

Hasil: berhasil. Jadwal bisa dibuat, dilihat, dan dihapus. Backup otomatis juga benar-benar berjalan.

### Langkah 10. Menguji info dan menghapus folder

```
python3 -m backup info mybackup
python3 -m backup delete mybackup
python3 -m backup list
```

Yang terjadi: menampilkan info info dari folder backup. Delete menghapus folder mybackup dan menyatakan bahwa itu sudah dihapus. Penghapusan ini bisa dilakukan karena jadwalnya sudah dilepas dulu. Setelah itu, list tidak menampilkan apa pun, yang berarti sudah tidak ada yang tersimpan.

Hasil: berhasil.


## Ringkasan Hasil

Semua fitur utama berjalan sesuai rancangan, yaitu pembuatan folder, melihat daftar folder, penamaan backup berdasarkan tanggal dan waktu, pemeriksaan checksum (termasuk deteksi ketidakcocokan), penjadwalan lewat cron, backup otomatis, pelepasan jadwal, melihat info backup, dan penghapusan folder backup.


## Temuan Masalah: Backup Terlalu Sering Memenuhi Storage

Selama pengujian dengan jadwal setiap menit, setiap jadwal menghasilkan satu folder zip baru. Kalau jadwalnya terlalu sering dan dibiarkan berjalan lama, zip akan terus menumpuk di folder tujuan dan storage bisa penuh.

Solusi yang terpikir adalah menghapus arsip paling lama secara otomatis. Namun, ada risiko baru: kalau terjadi kesalahan pada kode atau folder, backup baru bisa gagal sementara zip lama sudah terlanjur terhapus. Akibatnya, semua arsip lama bisa hilang tanpa ada backup pengganti, sehingga sistem tidak punya backup sama sekali.
