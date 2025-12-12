from dataclasses import dataclass 
from typing import List
from abc import ABC, abstractmethod

@dataclass
class Course:
    code: str
    name: str
    credits: int
    prerequisites: List[str] = None

@dataclass
class Student:
    name: str
    student_id: str
    semester: int
    completed_courses: List[str]

# ============================================
# KODE SEBELUM REFACTORING (CONTOH BURUK)
# ============================================

class ValidationManager:  # MELANGGAR SRP, OCP, dan DIP
    def validate_registration(self, student: Student, course: Course, credits_taken: int) -> bool:
        print(f"Validasi registrasi {student.name} untuk mata kuliah {course.code}")
        
        # VALIDASI SKS (Pelanggaran SRP: Logika validasi SKS dan prasyarat dalam satu method)
        if credits_taken + course.credits > 24:  # Hardcoded batas maksimum
            print(f"❌ Gagal: Total SKS melebihi batas maksimum (24)")
            return False
        elif course.credits < 1:
            print(f"❌ Gagal: SKS mata kuliah tidak valid")
            return False
            
        # VALIDASI PRASYARAT (Pelanggaran OCP: Logika if/else sulit dikembangkan)
        if course.prerequisites:
            if course.prerequisites == ["admin_approval"]:  # Kasus khusus
                print("⚠️  Perlu persetujuan admin")
                return True
            else:
                for prereq in course.prerequisites:
                    if prereq not in student.completed_courses:
                        print(f"❌ Gagal: Prasyarat {prereq} belum dipenuhi")
                        return False
        
        # LOGIKA LAINNYA (Pelanggaran SRP: Banyak tanggung jawab dalam satu class)
        if student.semester < 3 and course.code.startswith("ADV"):
            print(f"❌ Gagal: Mata kuliah tingkat lanjut untuk semester {student.semester}")
            return False
            
        print("✅ Validasi berhasil")
        return True

# ============================================
# IMPLEMENTASI SETELAH REFACTORING
# ============================================

# --- ABSTRAKSI (DIP/OCP) ---
class IValidationRule(ABC):
    """Abstract base class untuk semua aturan validasi (DIP)"""
    @abstractmethod
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        """Validasi aturan tertentu"""
        pass

class IValidationHandler(ABC):
    """Handler untuk mengelola eksekusi aturan validasi (Chain of Responsibility)"""
    @abstractmethod
    def set_next(self, handler: 'IValidationHandler') -> 'IValidationHandler':
        """Set handler berikutnya dalam rantai"""
        pass
    
    @abstractmethod
    def handle(self, student: Student, course: Course, context: dict = None) -> tuple[bool, list[str]]:
        """Handle validasi dan teruskan ke handler berikutnya"""
        pass

# --- IMPLEMENTASI RULE KHUSUS (SRP) ---

# 1. VALIDASI SKS - CreditLimitRule (SRP: hanya menangani batas SKS)
class CreditLimitRule(IValidationRule):
    def __init__(self, max_credits: int = 24):
        self.max_credits = max_credits
    
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        current_credits = context.get('current_credits', 0) if context else 0
        
        if current_credits + course.credits > self.max_credits:
            return False, f"Total SKS ({current_credits + course.credits}) melebihi batas maksimum ({self.max_credits})"
        return True, "Validasi SKS berhasil"

# 2. VALIDASI SKS - CreditValueRule (SRP: hanya menangani nilai SKS)
class CreditValueRule(IValidationRule):
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        if course.credits < 1:
            return False, f"SKS mata kuliah ({course.credits}) tidak valid"
        return True, "Nilai SKS valid"

# 3. VALIDASI PRASYARAT - PrerequisiteRule (SRP: hanya menangani prasyarat)
class PrerequisiteRule(IValidationRule):
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        if not course.prerequisites:
            return True, "Tidak ada prasyarat"
        
        if course.prerequisites == ["admin_approval"]:
            return True, "Memerlukan persetujuan admin"
        
        missing_prereqs = []
        for prereq in course.prerequisites:
            if prereq not in student.completed_courses:
                missing_prereqs.append(prereq)
        
        if missing_prereqs:
            return False, f"Prasyarat belum dipenuhi: {', '.join(missing_prereqs)}"
        return True, "Semua prasyarat terpenuhi"

# 4. VALIDASI LEVEL SEMESTER - SemesterLevelRule (SRP: hanya menangani level semester)
class SemesterLevelRule(IValidationRule):
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        if student.semester < 3 and course.code.startswith("ADV"):
            return False, f"Mata kuliah tingkat lanjut tidak diperbolehkan untuk semester {student.semester}"
        return True, "Level semester valid"

# --- CHAIN OF RESPONSIBILITY PATTERN ---
class ValidationRuleHandler(IValidationHandler):
    def __init__(self, rule: IValidationRule = None):
        self._next_handler = None
        self._rule = rule
    
    def set_next(self, handler: 'IValidationHandler') -> 'IValidationHandler':
        self._next_handler = handler
        return handler
    
    def handle(self, student: Student, course: Course, context: dict = None) -> tuple[bool, list[str]]:
        """Execute validation rule and pass to next handler if exists"""
        messages = []
        
        if self._rule:
            is_valid, message = self._rule.validate(student, course, context)
            messages.append(message)
            
            if not is_valid:
                return False, messages
        
        if self._next_handler:
            next_is_valid, next_messages = self._next_handler.handle(student, course, context)
            messages.extend(next_messages)
            return next_is_valid, messages
        
        return True, messages

# --- CLASS KOORDINATOR (SRP) ---
class RegistrationValidator:
    """Class dengan tanggung jawab tunggal: Mengkoordinasi validasi registrasi"""
    def __init__(self):
        self._handler_chain = None
    
    def setup_validation_chain(self, *rules: IValidationRule):
        """Setup validation chain using provided rules"""
        if not rules:
            return
        
        # Create first handler
        self._handler_chain = ValidationRuleHandler(rules[0])
        
        # Chain the rest
        current_handler = self._handler_chain
        for rule in rules[1:]:
            current_handler = current_handler.set_next(ValidationRuleHandler(rule))
    
    def validate(self, student: Student, course: Course, current_credits: int = 0) -> tuple[bool, list[str]]:
        """Validate student registration for a course"""
        if not self._handler_chain:
            return True, ["No validation rules configured"]
        
        context = {'current_credits': current_credits}
        return self._handler_chain.handle(student, course, context)

# --- CHALLENGE: PEMBUKTIAN OCP ---

# Validasi baru 1: Validasi IPK
class GPARule(IValidationRule):
    def __init__(self, min_gpa: float = 2.0):
        self.min_gpa = min_gpa
    
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        # Simulasi data IPK
        student_gpa = context.get('gpa', 3.0) if context else 3.0
        
        if course.code.startswith("ADV") and student_gpa < 3.0:
            return False, f"IPK ({student_gpa}) tidak memenuhi syarat untuk mata kuliah lanjut"
        
        if student_gpa < self.min_gpa:
            return False, f"IPK ({student_gpa}) di bawah minimum ({self.min_gpa})"
        
        return True, "Validasi IPK berhasil"

# Validasi baru 2: Validasi Kuota Kelas
class ClassQuotaRule(IValidationRule):
    def __init__(self, max_capacity: int = 40):
        self.max_capacity = max_capacity
    
    def validate(self, student: Student, course: Course, context: dict = None) -> tuple[bool, str]:
        # Simulasi jumlah pendaftar
        current_enrollment = context.get('current_enrollment', 0) if context else 0
        
        if current_enrollment >= self.max_capacity:
            return False, f"Kuota kelas penuh ({current_enrollment}/{self.max_capacity})"
        
        return True, "Kuota tersedia"

# ============================================
# FUNGSI TEST
# ============================================

def test_before_refactoring():
    print("=== TEST SEBELUM REFACTORING ===")
    
    student = Student(
        name="Andi",
        student_id="20230001",
        semester=4,
        completed_courses=["CS101", "CS102", "MATH101"]
    )
    
    course = Course(
        code="CS201",
        name="Algoritma dan Struktur Data",
        credits=3,
        prerequisites=["CS101"]
    )
    
    validator = ValidationManager()
    
    # Test 1: Validasi berhasil
    print("\nTest 1 - Validasi Berhasil:")
    result = validator.validate_registration(student, course, 18)
    print(f"Hasil: {'Berhasil' if result else 'Gagal'}")
    
    # Test 2: SKS melebihi batas
    print("\nTest 2 - SKS melebihi batas:")
    result = validator.validate_registration(student, course, 23)
    print(f"Hasil: {'Berhasil' if result else 'Gagal'}")

def test_after_refactoring():
    print("\n=== TEST SETELAH REFACTORING ===")
    student = Student(
        name="Andi",
        student_id="20230001",
        semester=4,
        completed_courses=["CS101", "CS102", "MATH101"]
    )
    
    course = Course(
        code="CS201",
        name="Algoritma dan Struktur Data",
        credits=3,
        prerequisites=["CS101"]
    )

    # Setup validator with rules
    reg_validator = RegistrationValidator()
    reg_validator.setup_validation_chain(
        CreditValueRule(),
        CreditLimitRule(max_credits=24),
        PrerequisiteRule(),
        SemesterLevelRule()
    )

    # Test 1: Valid
    print("\nTest 1 - Valid:")
    valid, messages = reg_validator.validate(student, course, current_credits=18)
    for m in messages:
        print("-", m)
    print("Hasil:", "Berhasil" if valid else "Gagal")

    # Test 2: Missing Prereq
    print("\nTest 2 - Missing Prereq:")
    student2 = Student(
        name="Budi",
        student_id="20230002",
        semester=2,
        completed_courses=[]
    )
    course2 = Course(code="ADV301", name="Advanced Topics", credits=3, prerequisites=["CS101"])
    valid, messages = reg_validator.validate(student2, course2, current_credits=12)
    for m in messages:
        print("-", m)
    print("Hasil:", "Berhasil" if valid else "Gagal")

    # Test 3: With new GPARule and ClassQuotaRule (OCP proof)
    print("\nTest 3 - OCP Proof (GPA & Quota):")
    reg_validator2 = RegistrationValidator()
    reg_validator2.setup_validation_chain(
        CreditValueRule(),
        CreditLimitRule(),
        PrerequisiteRule(),
        SemesterLevelRule(),
        GPARule(min_gpa=3.0),
        ClassQuotaRule(max_capacity=30)
    )
    # context includes gpa and current_enrollment
    student3 = Student(name="Cici", student_id="20230003", semester=5, completed_courses=["CS101", "CS102"])
    course3 = Course(code="ADV401", name="Advanced Research", credits=3, prerequisites=["CS101"])
    valid, messages = reg_validator2.validate(student3, course3, current_credits=12)
    for m in messages:
        print("-", m)
    print("Hasil:", "Berhasil" if valid else "Gagal")

if __name__ == "__main__":
    test_before_refactoring()
    test_after_refactoring()
