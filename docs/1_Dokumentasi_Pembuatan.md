# Dokumentasi Pembuatan
## Sistem Backup Otomatis Berbasis Linux dengan Cron

Proyek mata kuliah Sistem Operasi, Teknik Informatika, Politeknik Negeri Jakarta.
Dosen pembina: Dr. Defiana Arnaldy.

Anggota kelompok: Muhammad Faiz Ramadhan Anhein (2607411035), Muhammad Kinan Ahsan (2607411037), Gabriel Maruli Malau (2607411038), dan Farrel Ahmad Fabian Chaniago (2607411033).

Repositori: https://github.com/MKinanA/backup


## Gambaran Singkat

Program ini adalah alat backup lewat command line untuk Linux yang dibuat dengan Python. Pengguna membuat "profil backup" yang berisi nama, folder atau file sumber, dan folder tujuan. Profil bisa dijalankan manual atau dijadwalkan lewat cron supaya backup berjalan otomatis. Setiap backup disimpan sebagai arsip .tar.gz. Nama arsip berisi nama profil, tanggal dan waktu pembuatan, serta checksum SHA-256 supaya isi arsip bisa diperiksa lagi.

Pola umum pemakaian:

```
python3 -m backup <perintah> <argumen>
```

Perintah yang tersedia yaitu list, create, info, modify, validate, run, check, schedule, dan delete.


## Langkah-langkah Pembuatan

### Langkah 1. Menyiapkan lingkungan kerja

Yang dibutuhkan adalah Python 3.12 atau lebih baru, git, cron (service-nya harus aktif), python3-venv, dan paket Python python-crontab.

```
sudo apt install git cron python3-venv
git clone https://github.com/MKinanA/backup.git
cd backup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Yang terjadi: git, cron, dan python3-venv terpasang lewat apt. Perintah git clone mengunduh isi repositori ke folder baru bernama backup. Perintah python3 -m venv membuat folder venv untuk proyek ini, lalu source venv/bin/activate mengaktifkannya (prompt terminal jadi diawali "(venv)"). Terakhir, pip install membaca requirements.txt dan memasang python-crontab ke dalam venv.

Isi requirements.txt hanya satu baris:

```
python-crontab
```

### Langkah 2. Menyusun struktur project

Struktur folder yang dipakai, satu perintah satu file:

```
backup/
├── README.md
├── test-cases.md
├── requirements.txt
├── .gitignore
└── backup/
    ├── __init__.py
    ├── __main__.py
    ├── list.py  create.py  info.py  modify.py  validate.py
    ├── run.py  check.py  schedule.py  delete.py
    └── utils/
        ├── __init__.py
        ├── database.py
        ├── open_file_with_lock.py
        └── expected_exception.py
```

Isi .gitignore yang relevan:

```
venv
database.json
cron.log
```

Yang terjadi: karena setiap perintah dipisah ke file sendiri, tiap fitur lebih mudah dicari dan diuji. File database.json dan cron.log tidak perlu dibuat manual karena akan muncul saat program dipakai. Keduanya dimasukkan ke .gitignore supaya data profil dan log tidak ikut ter-upload ke GitHub.

### Langkah 3. Membuat utilitas dasar (folder utils)

Dibuat lebih dulu karena dipakai oleh semua perintah.

**a. expected_exception.py**

```python
EXPECTED_EXCEPTION_ATTR = 'is_expected'

def expected_exception(exception: BaseException) -> BaseException:
    setattr(exception, EXPECTED_EXCEPTION_ATTR, True)
    return exception
```

Yang terjadi: fungsi ini menambahkan tanda "is_expected" pada sebuah error. Di __main__.py, error yang punya tanda ini ditampilkan sebagai satu baris pesan yang diawali "Error: ..." (misalnya profil tidak ditemukan atau folder tidak ada). Error yang tidak punya tanda tetap menampilkan traceback lengkap supaya lebih mudah dicari penyebabnya.

**b. open_file_with_lock.py**

```python
from os import open as osopen, O_CREAT, fsync
from fcntl import flock, LOCK_EX, LOCK_UN, LOCK_SH
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def open_file_with_lock(path: str | Path, shared_readonly: bool = False):
    with open(path, 'r' if shared_readonly else 'r+', opener=lambda path, flags: osopen(path, flags | O_CREAT)) as file:
        flock(file, LOCK_SH if shared_readonly else LOCK_EX)
        try: yield file
        finally:
            file.flush()
            fsync(file.fileno())
            flock(file, LOCK_UN)
```

Yang terjadi: file dibuka (dan dibuat kalau belum ada), lalu dikunci memakai flock. Saat dibaca, beberapa proses masih boleh mengaksesnya bersamaan. Saat ditulis, hanya satu proses yang boleh mengubah file. Ini diperlukan karena backup dari cron dan perintah pengguna bisa mengakses database pada waktu yang sama. Setelah selesai, isi file disimpan ke disk dan kuncinya dilepas.

**c. database.py**

```python
DATABASE_PATH = (Path(__file__).parent.parent / 'database.json').resolve()
TEMP_DATABASE_PATH = Path(str(DATABASE_PATH) + '.tmp')

with open_file_with_lock(TEMP_DATABASE_PATH) as temp_database_file:
    temp_database_file.seek(0)
    temp_database_file.truncate()
    temp_database_file.write(jsondumps(database_dict, indent=4))
replace(TEMP_DATABASE_PATH, DATABASE_PATH)
```

Yang terjadi: data profil disimpan sebagai JSON di database.json. Saat ada perubahan, data baru ditulis dulu ke file sementara (database.json.tmp). Setelah itu, file sementara menggantikan database.json lewat os.replace. Jadi, kalau program berhenti saat sedang menulis, database lama tetap aman. Kalau database.json belum ada, file dibuat otomatis saat pertama kali dibutuhkan. Isinya memiliki satu kunci "profiles" berupa daftar profil, dan tiap profil punya tiga field: name, source_path, dan backup_path.

### Langkah 4. Membuat bagian awal program

__init__.py mengimpor semua modul perintah, sedangkan __main__.py memakai argparse untuk membuat sub-perintah. Setiap modul punya fungsi register_subparser untuk mendaftarkan perintah dan execute untuk menjalankannya. __main__.py juga membatasi program agar dipakai di Linux:

```python
if platform != 'linux':
    if osname == 'posix': print('WARNING: POSIX-like non-linux OS detected, support is not guaranteed.')
    else: raise SystemExit('This tool is intended for Linux only.')
```

Untuk mengecek:

```
python3 -m backup --help
```

Yang terjadi: Python menjalankan paket backup lewat __main__.py, lalu argparse menampilkan menu bantuan yang berisi sembilan perintah (list, create, info, modify, validate, run, check, schedule, delete) dan penjelasan singkatnya. Saat pertama kali dijalankan, database.json juga dibuat otomatis.

### Langkah 5. Membuat perintah untuk mengelola profil

**create**

```python
profiles.append({
    'name': profile_name,
    'source_path': str(args.source_path.resolve()),
    'backup_path': str(args.backup_path.resolve()),
})
```

```
python3 -m backup create mybackup ~/Documents ~/Backups
```

Yang terjadi: program mengecek dulu apakah nama "mybackup" sudah dipakai. Kalau belum, kedua path diubah menjadi path absolut (misalnya /home/gabrielsigma/Documents) lewat resolve(), supaya tetap benar saat dijalankan cron dari folder lain. Profil lalu disimpan ke database.json dan muncul pesan bahwa profil baru berhasil dibuat. Kalau namanya sudah ada, muncul pesan error dan tidak ada data baru yang disimpan.

**list**

```
python3 -m backup list
```

Yang terjadi: program membaca database.json dan menampilkan nama setiap profil, satu nama per baris. Kalau belum ada profil, tidak ada yang ditampilkan.

**info**

```
python3 -m backup info mybackup
```

Yang terjadi: program mencari profil bernama "mybackup" dan menampilkan field-nya (name, source_path, backup_path). Kalau profilnya tidak ada, muncul pesan error bahwa profil tidak ditemukan.

**modify**

```
python3 -m backup modify mybackup --source ~/NewDocuments --backup ~/NewBackups
```

Yang terjadi: program membandingkan path baru dengan path lama. Path yang berbeda dicatat sebagai perubahan. Program lalu menghapus profil lama dan membuatnya lagi dengan nilai baru, kemudian menyebutkan field yang berubah (source_path, backup_path, atau keduanya). Kalau tidak ada perubahan, program hanya menampilkan "Nothing changed." dan database tidak diubah.

**delete**

```
python3 -m backup delete mybackup
```

Yang terjadi: program mengecek crontab untuk melihat apakah profil ini masih terjadwal. Kalau masih terjadwal, penghapusan ditolak dan pengguna diminta melepas jadwal dulu. Kalau tidak terjadwal, profil dihapus dari database.json dan muncul pesan bahwa profil sudah dihapus. Arsip backup yang sudah ada di folder tujuan tidak ikut terhapus. Kalau crontab gagal diperiksa, program bertanya apakah profil tetap mau dihapus (y/n).

### Langkah 6. Membuat perintah validasi

```python
if not Path(source_path := profile['source_path']).exists():
    raise expected(FileNotFoundError(f'Source path `{source_path}` doesn\'t exist.'))
```

```
python3 -m backup validate mybackup
```

Yang terjadi: program memeriksa apakah source_path ada, lalu memastikan backup_path ada dan berbentuk folder. Kalau keduanya benar, muncul pesan "Nothing wrong was detected in mybackup." Kalau ada yang bermasalah, muncul pesan error yang menyebutkan path-nya. Fungsi ini juga dipanggil otomatis oleh run dan check, jadi backup tidak berjalan kalau path-nya bermasalah.

### Langkah 7. Membuat perintah run (bagian utama backup)

```python
BACKUP_ARCHIVE_FILE_EXTENSION = '.tar.gz'
BACKUP_ARCHIVE_HASH_ALGORITHM = 'sha256'
BACKUP_ARCHIVE_TIMESTAMP_FORMAT = '%Y-%m-%d-%H-%M-%S'

with opentar(backup_tar_path, 'w:gz') as backup_tar:
    if source_path.is_dir():
        for path in source_path.iterdir():
            backup_tar.add(path, arcname=path.name)
    else:
        backup_tar.add(source_path, arcname=source_path.name)

checksum = hash(backup_tar, BACKUP_ARCHIVE_HASH_ALGORITHM).hexdigest()
backup_tar_path.rename(f'{nama_tanpa_ekstensi} {checksum}{BACKUP_ARCHIVE_FILE_EXTENSION}')
```

```
python3 -m backup run mybackup
```

Yang terjadi:

1. Program mencari profil dan memeriksa path-nya.
2. Program membuat arsip kosong di folder tujuan dengan nama "mybackup <tanggal-jam>.tar.gz", misalnya "mybackup 2026-11-18-15-24-12.tar.gz".
3. Kalau sumbernya folder, isinya dimasukkan satu per satu ke arsip dan namanya ditampilkan di terminal. Kalau sumbernya satu file, file itu langsung dimasukkan.
4. Setelah arsip selesai dibuat, program membaca isinya dan menghitung checksum SHA-256.
5. Arsip diganti namanya dengan menambahkan checksum setelah timestamp. Nama akhirnya menjadi "mybackup 2026-11-18-15-24-12 <64 karakter checksum>.tar.gz".
6. Di terminal muncul pesan bahwa backup selesai, lokasi penyimpanan, nama arsip, dan checksum-nya.

### Langkah 8. Membuat perintah untuk mengecek checksum

```
python3 -m backup check mybackup
```

Yang terjadi:

1. Program membaca semua file di folder tujuan.
2. Nama tiap file diperiksa. File harus berakhiran .tar.gz, punya timestamp yang valid, memiliki 64 karakter heksadesimal di bagian checksum, dan nama profilnya cocok. File yang tidak memenuhi syarat, misalnya file lain milik pengguna, akan diabaikan.
3. Untuk setiap arsip yang dikenali, program menghitung ulang SHA-256 dari isi file dan membandingkannya dengan checksum yang tertulis di namanya.
4. Kalau sama, arsip ditandai OK. Kalau berbeda, muncul "WARNING: CHECKSUM MISMATCH!", yang berarti arsip berubah atau rusak sejak dibuat.
5. Di akhir, program menampilkan ringkasan jumlah arsip yang tidak cocok, jumlah arsip yang dikenali, dan total file di folder. Kalau semuanya cocok muncul "Good.". Kalau ada yang tidak cocok, muncul saran untuk memeriksa arsip dan program keluar dengan kode 1.

### Langkah 9. Membuat perintah penjadwalan

Program memakai python-crontab untuk mengubah crontab milik user. Perintah yang ditulis ke crontab dari schedule.py adalah:

```
(cd <folder proyek> && { python -m backup run <nama>; python -m backup check <nama>; }; echo) >> <folder proyek>/cron.log 2>&1
```

Cara menjalankannya:

```
python3 -m backup schedule mybackup
python3 -m backup schedule mybackup --set "* * * * *"
python3 -m backup schedule mybackup --set delete
```

Yang terjadi pada perintah pertama (tanpa --set): program hanya membaca crontab dan memberi tahu apakah profil sudah terjadwal beserta ekspresi cron-nya, atau belum.

Yang terjadi pada perintah kedua (--set dengan ekspresi cron): ekspresi diperiksa dulu dengan CronSlices.is_valid. Kalau tidak valid, perintah ditolak dengan pesan error. Kalau valid dan profil belum punya cron job, program membuat job baru di crontab user dengan perintah di atas dan komentar "sbtfl mybackup" sebagai penanda. Kalau job sudah ada, jadwalnya hanya diperbarui. Contoh "* * * * *" berarti dijalankan setiap menit.

Yang terjadi pada perintah ketiga (--set delete, atau kata lain seperti remove, unschedule, none): cron job profil tersebut dicari lewat komentarnya lalu dihapus dari crontab. Job milik profil lain atau program lain tidak ikut dihapus.

Yang terjadi setiap kali jadwal tiba: cron pindah ke folder project, menjalankan python -m backup run, lalu menjalankan python -m backup check untuk memeriksa checksum arsip. Semua pesan yang muncul ditambahkan ke cron.log. Python yang dipakai adalah Python yang aktif saat perintah schedule dijalankan, jadi virtual environment ikut digunakan. Hasilnya, setiap jadwal menambah satu arsip .tar.gz baru di folder tujuan dan isi cron.log bertambah.

### Langkah 10. Melakukan pengujian bertahap

Setiap perintah diuji setelah selesai dibuat. Penjadwalan cron diuji paling akhir setelah run dan check dipastikan berjalan. Hasil pengujiannya ada di dokumen kedua (2_Dokumentasi_Uji_Coba.md).


## Perbedaan Rancangan Awal dan Hasil Akhir

1. Proposal menyebut pengarsipan memakai perintah tar. Di program yang dibuat, pengarsipan memakai modul tarfile dari Python. Hasilnya tetap berupa arsip tar.gz yang bisa dibuka dengan tar biasa.
2. Proposal membayangkan satu script dengan satu konfigurasi. Hasil akhirnya memakai konsep profil, jadi satu alat bisa mengelola beberapa backup dengan sumber, tujuan, dan jadwal yang berbeda.
3. Proposal menyebut database.json berada di root project. Pada program yang dibuat, file itu berada di dalam folder backup/ sebagai bagian dari paket Python.
4. Pemeriksaan checksum (Should Have) sudah selesai dan dijalankan otomatis setiap kali backup terjadwal berjalan.
5. Penghapusan backup lama otomatis (Could Have) belum selesai. Alasannya dijelaskan di bagian berikut.
6. Fitur pemulihan (restore) belum dibuat. Arsip masih dibuka secara manual dengan perintah tar.