# REFACTORING SISTEM VALIDASI REGISTRASI MAHASISWA

## ANALISIS PELANGGARAN SOLID

### 1. Single Responsibility Principle (SRP) - PELANGGARAN
**Class ValidationManager (Before Refactoring):**
- Validasi batas SKS (24 SKS maksimum)
- Validasi nilai SKS minimal
- Validasi prasyarat mata kuliah
- Validasi level semester
- Logika khusus untuk persetujuan admin
- Menampilkan output langsung

**Konsekuensi:** 
- High coupling antar fungsionalitas
- Sulit untuk unit testing
- Perubahan di satu area berisiko mempengaruhi area lain

### 2. Open/Closed Principle (OCP) - PELANGGARAN
**Masalah:**
- Nilai batas SKS (24) hardcoded
- If/else statements untuk validasi prasyarat
- Untuk tambah validasi baru harus modifikasi class utama

**Konsekuensi:**
- Tidak scalable
- Setiap perubahan berisiko regression
- Violates "closed for modification"

### 3. Dependency Inversion Principle (DIP) - PELANGGARAN
**Masalah:**
- ValidationManager bergantung pada detail implementasi
- Tidak ada abstraksi untuk strategi validasi
- High-level module coupled dengan low-level details

**Konsekuensi:**
- Sulit untuk dependency injection
- Testing sulit tanpa mock objects
- Tight coupling

## SOLUSI IMPLEMENTASI

### 1. IMPLEMENTASI DIP/OCP
- **IValidationRule**: Abstract class sebagai kontrak untuk semua aturan validasi
- **IValidationHandler**: Interface untuk Chain of Responsibility pattern
- Bergantung pada abstraksi, bukan implementasi konkrit

### 2. IMPLEMENTASI SRP
- **CreditLimitRule**: Hanya validasi batas SKS
- **PrerequisiteRule**: Hanya validasi prasyarat  
- **GPARule**: Hanya validasi IPK
- **RegistrationValidator**: Hanya mengkoordinasi validasi

### 3. PEMBUKTIAN OCP
- **GPARule**: Ditambahkan tanpa mengubah kode yang ada
- **ClassQuotaRule**: Ditambahkan tanpa modifikasi
- **ScheduleConflictRule**: Ditambahkan sebagai ekstensi


## KEUNTUNGAN SETELAH REFACTORING

1. **Maintainability**: Setiap perubahan isolasi dalam class tertentu
2. **Testability**: Bisa test setiap rule secara terpisah
3. **Scalability**: Mudah tambah aturan validasi baru
4. **Flexibility**: Bisa konfigurasi aturan berbeda untuk skenario berbeda
5. **Reusability**: Rule bisa digunakan di berbagai context

## PELAJARAN YANG DIDAPAT

1. **SRP**: Fokus pada separation of concerns untuk kode yang lebih bersih
2. **OCP**: Design untuk extension, bukan modification
3. **DIP**: Abstraksi adalah kunci untuk loose coupling
4. **Patterns**: Chain of Responsibility cocok untuk pipeline processing
