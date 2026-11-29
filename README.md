# Survival NPC Decision-Making System

Implementasi tugas Game Development tentang pengambilan keputusan NPC secara otonom pada Survival Game.

Program menggunakan **Python Standard Library** tanpa library khusus untuk algoritma Decision-Making.

## Empat pendekatan Game AI

### 1. Decision Tree
Pohon keputusan dengan node kondisi dan node aksi. NPC mengevaluasi jarak musuh, Health, Hunger, Stamina, dan persediaan makanan untuk menentukan tindakan.

### 2. Behaviour Tree
Menggunakan struktur:
- **Selector**: mencoba child berdasarkan prioritas sampai ada yang berhasil.
- **Sequence**: menjalankan child secara berurutan dan gagal jika salah satu child gagal.
- **Condition**: memeriksa kondisi NPC.
- **Action**: menetapkan tindakan NPC.

### 3. Fuzzy Logic
Menggunakan inferensi Mamdani:
1. Fuzzifikasi kondisi NPC.
2. Evaluasi aturan fuzzy dengan operator AND (minimum).
3. Agregasi keluaran dengan operator maksimum.
4. Defuzzifikasi menggunakan metode Centroid diskrit.

Variabel yang dipertimbangkan mencakup Health, tingkat bahaya musuh, Hunger, Stamina, persediaan, dan waktu. Aturan juga membedakan keputusan makan dari mencari makanan ketika persediaan kosong.

### 4. Markov Chain
Menggunakan state PATROL, COMBAT, FLEE, FORAGE, REST, dan GATHER. Probabilitas transisi dasar disesuaikan dengan kondisi NPC, dinormalisasi, lalu digunakan untuk memilih state berikutnya.

## Kondisi NPC
- Health dan Hunger
- Stamina
- Jarak musuh
- Kepemilikan senjata
- Persediaan makanan
- Material
- Kondisi siang atau malam

## Tindakan NPC
Melarikan diri, menyerang, bertahan, makan, mencari makanan, istirahat, mengumpulkan sumber daya, dan berpatroli.

## Cara menjalankan

Persyaratan: Python 3.8 atau lebih baru. Tidak perlu menginstal package tambahan.

~~~bash
python main.py
~~~

## Isi program
1. Pemeriksaan dasar menggunakan assertion.
2. Perbandingan keputusan empat algoritma pada lima skenario Survival Game.
3. Simulasi enam ronde untuk melihat perubahan kondisi NPC dan keputusan yang diambil.

## Catatan
Program ini merupakan simulasi pengambilan keputusan NPC berbasis terminal (CMD), bukan game visual yang dapat dimainkan. Efek tindakan dibuat sederhana agar mekanisme keputusan setiap algoritma dapat diamati dan dipelajari.

## Struktur repository

~~~
npc-decision-making/
├── main.py
└── README.md
~~~
