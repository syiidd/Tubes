#!/bin/bash
# Dijalankan otomatis oleh image mysql saat database pertama kali dibuat.
# Memakai akun_aplikasi.sql yang sama dengan versi Laragon. Bedanya: backend ada di container lain,
# jadi akun harus boleh login dari luar 'localhost'. Port MySQL sendiri hanya dibuka untuk 127.0.0.1.
set -eu
sql=$(< "${AKUN_SQL:-/akun_aplikasi.sql}")
sql=${sql//__APP_PASSWORD__/$APP_PASSWORD}
sql=${sql//"@'localhost'"/"@'%'"}
MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot <<< "$sql"
