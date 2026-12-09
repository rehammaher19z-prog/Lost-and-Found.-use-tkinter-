
import sqlite3
import hashlib
import secrets
import hmac


# =====================================
# 1. DATABASE CONNECTION
# =====================================

def get_db_connection():
    con = sqlite3.connect("lost_found.db")
    con.execute("PRAGMA foreign_keys = ON")
    return con


# =====================================
# 2. CREATE TABLES
# =====================================

def create_tables():

    con = get_db_connection()
    cursor = con.cursor()

    # Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    # Categories Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        )
    """)

    # Items Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            date TEXT NOT NULL,

            type TEXT NOT NULL
                CHECK (type IN ('LOST', 'FOUND')),

            status TEXT NOT NULL DEFAULT 'ACTIVE'
                CHECK (status IN ('ACTIVE', 'RESOLVED')),

            user_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,

            FOREIGN KEY (user_id)
                REFERENCES users(user_id),

            FOREIGN KEY (category_id)
                REFERENCES categories(category_id)
        )
    """)

    con.commit()
    con.close()


# =====================================
# 3. PASSWORD HASHING
# =====================================

def hash_password(password, salt):

    password_hash = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        300000
    )

    return password_hash.hex()


# =====================================
# 4. CHECK PHONE
# =====================================

def check_phone(phone):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT user_id
        FROM users
        WHERE phone = ?
    """, (phone,))

    user = cursor.fetchone()

    con.close()

    return user is not None


# =====================================
# 5. REGISTER USER
# =====================================

def register_user(name, phone, password):

    if check_phone(phone):
        return False

    salt = secrets.token_bytes(16)

    password_hash = hash_password(password, salt)

    con = get_db_connection()
    cursor = con.cursor()

    try:

        cursor.execute("""
            INSERT INTO users
            (name, phone, password_hash, salt)
            VALUES (?, ?, ?, ?)
        """, (
            name,
            phone,
            password_hash,
            salt.hex()
        ))

        con.commit()

        user_id = cursor.lastrowid

        return user_id

    except sqlite3.IntegrityError:
        return False

    finally:
        con.close()


# =====================================
# 6. LOGIN USER
# =====================================

def login_user(phone, password):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT user_id, name, phone, password_hash, salt
        FROM users
        WHERE phone = ?
    """, (phone,))

    user = cursor.fetchone()

    con.close()

    if user is None:
        return None

    user_id, name, phone, saved_hash, saved_salt = user

    salt = bytes.fromhex(saved_salt)

    entered_hash = hash_password(password, salt)

    if hmac.compare_digest(entered_hash, saved_hash):
        return user_id, name, phone

    return None


# =====================================
# 7. INSERT CATEGORY
# =====================================

def insert_category(category_name):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO categories (category_name)
        VALUES (?)
    """, (category_name,))

    con.commit()

    cursor.execute("""
        SELECT category_id
        FROM categories
        WHERE category_name = ?
    """, (category_name,))

    category = cursor.fetchone()

    con.close()

    return category[0]


# =====================================
# 8. GET ALL CATEGORIES
# =====================================

def get_all_categories():

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT * FROM categories
        ORDER BY category_name
    """)

    categories = cursor.fetchall()

    con.close()

    return categories


# =====================================
# 9. ADD DEFAULT CATEGORIES
# =====================================

def add_default_categories():

    categories = [
        "Electronics",
        "Books",
        "Clothes",
        "Accessories",
        "Bags",
        "Keys",
        "Other"
    ]

    for category in categories:
        insert_category(category)


# =====================================
# 10. INSERT ITEM
# =====================================

def insert_items(
    item_name,
    description,
    location,
    date,
    item_type,
    user_id,
    category_id
):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        INSERT INTO items
        (
            item_name,
            description,
            location,
            date,
            type,
            user_id,
            category_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        item_name,
        description,
        location,
        date,
        item_type.upper(),
        user_id,
        category_id
    ))

    con.commit()
    item_id = cursor.lastrowid

    con.close()

    return item_id


# =====================================
# 11. GET ALL ITEMS
# =====================================
# هنستخدمها فى صفحه brawser
def get_all_items():

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT
            items.item_id,
            items.item_name,
            items.description,
            items.location,
            items.date,
            items.type,
            items.status,
            users.name,
            users.phone,
            categories.category_name

        FROM items

        JOIN users
        ON items.user_id = users.user_id

        JOIN categories
        ON items.category_id = categories.category_id

        ORDER BY items.item_id DESC
    """)

    items = cursor.fetchall()

    con.close()

    return items


# =====================================
# 12. GET USER ITEMS
# =====================================
# هنستخدمها فى صفحه my_report
def get_user_items(user_id):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT
            items.item_id,
            items.item_name,
            items.description,
            items.location,
            items.date,
            items.type,
            items.status,
            users.name,
            users.phone,
            categories.category_name

        FROM items

        JOIN users
        ON items.user_id = users.user_id

        JOIN categories
        ON items.category_id = categories.category_id

        WHERE items.user_id = ?

        ORDER BY items.item_id DESC
    """, (user_id,))

    items = cursor.fetchall()

    con.close()

    return items


# =====================================
# 13. SEARCH ITEM
# =====================================

def search_item(item_name):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT
            items.item_id,
            items.item_name,
            items.description,
            items.location,
            items.date,
            items.type,
            items.status,
            users.name,
            users.phone,
            categories.category_name

        FROM items

        JOIN users
        ON items.user_id = users.user_id

        JOIN categories
        ON items.category_id = categories.category_id

        WHERE items.item_name LIKE ?

        ORDER BY items.item_id DESC
    """, (f"%{item_name}%",))

    results = cursor.fetchall()

    con.close()

    return results


# =====================================
# 14. UPDATE ITEM
# =====================================

def update_item(
    item_id,
    user_id,
    item_name,
    description,
    location,
    date,
    item_type,
    category_id
):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        UPDATE items

        SET
            item_name = ?,
            description = ?,
            location = ?,
            date = ?,
            type = ?,
            category_id = ?

        WHERE item_id = ?
        AND user_id = ?
    """, (
        item_name,
        description,
        location,
        date,
        item_type.upper(),
        category_id,
        item_id,
        user_id
    ))

    con.commit()

    updated = cursor.rowcount > 0

    con.close()

    return updated


# =====================================
# 15. UPDATE ITEM STATUS
# =====================================

def update_item_status(item_id, user_id, status):

    status = status.upper()

    if status not in ("ACTIVE", "RESOLVED"):
        return False

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        UPDATE items

        SET status = ?

        WHERE item_id = ?
        AND user_id = ?
    """, (status, item_id, user_id))

    con.commit()

    updated = cursor.rowcount > 0

    con.close()

    return updated


# =====================================
# 16. DELETE ITEM
# =====================================

def delete_item(item_id, user_id):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        DELETE FROM items

        WHERE item_id = ?
        AND user_id = ?
    """, (item_id, user_id))

    con.commit()

    deleted = cursor.rowcount > 0

    con.close()

    return deleted


# =====================================
# 17. DASHBOARD COUNTS
# =====================================

def get_dashboard_counts(user_id):

    con = get_db_connection()
    cursor = con.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            COALESCE(SUM(CASE WHEN type = 'LOST' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN type = 'FOUND' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN status = 'ACTIVE' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN status = 'RESOLVED' THEN 1 ELSE 0 END), 0)
        FROM items
        WHERE user_id = ?
    """, (user_id,))

    total, lost, found, active, resolved = cursor.fetchone()

    con.close()

    return total, lost, found, active, resolved


# =====================================
# 18. RUN DATABASE
# =====================================

if __name__ == "__main__":

    create_tables()
    add_default_categories()

    print("Database created successfully!")


















# اسم الدالة	إمتى نستخدمها؟
# get_db_connection()	لما نحتاج نتصل بقاعدة البيانات
# create_tables()	عند بداية تشغيل البرنامج لإنشاء الجداول
# hash_password()	أثناء تسجيل الحساب والتحقق من كلمة المرور
# check_phone()	قبل تسجيل حساب جديد
# register_user()	لما المستخدم يضغط Register
# login_user()	لما المستخدم يضغط Login
# insert_category()	لما نضيف تصنيفًا
# get_all_categories()	لما نعرض التصنيفات في قائمة الاختيار
# add_default_categories()	لإضافة التصنيفات الأساسية
# insert_items()	لما المستخدم يضيف بلاغًا
# get_all_items()	لما نعرض كل البلاغات
# get_user_items()	لما نعرض بلاغات المستخدم الحالي
# search_item()	لما المستخدم يبحث عن بلاغ
# update_item()	لما المستخدم يعدّل بلاغًا
# update_item_status()	لما المستخدم يحل البلاغ
# delete_item()	لما المستخدم يحذف بلاغًا
# get_dashboard_counts()	لما نعرض إحصائيات المشروع









# المصطلح	معناه ببساطة
# fetchone()	هات أول صف من نتيجة البحث
# fetchall()	هات كل الصفوف
# commit()	احفظ التغييرات
# close()	اقفل الاتصال
# lastrowid	هات رقم آخر صف اتضاف
# rowcount	عدد الصفوف اللي اتأثرت بآخر أمر
# return	رجّع نتيجة الدالة
# None	مفيش قيمة أو مفيش نتيجة





# إحنا استخدمنا SQLite لتخزين بيانات مشروع Lost & Found، وقسمنا قاعدة البيانات إلى 3 جداول: Users وCategories وItems.

# جدول Users بيخزن بيانات المستخدمين، وجدول Categories بيخزن تصنيفات الأشياء، أما Items فهو المسؤول عن تخزين البلاغات.

# ربطنا الجداول باستخدام Foreign Keys، واستخدمنا JOIN علشان نقدر نعرض بيانات البلاغ مع اسم صاحبه وتصنيفه.

# كمان عملنا Functions منفصلة لكل عملية زي Register وLogin وInsert وSearch وUpdate وDelete، علشان نفصل التعامل مع قاعدة البيانات عن واجهة Tkinter.

# وبالنسبة لكلمات المرور، استخدمنا Hashing مع Salt بدل تخزين كلمة المرور بشكل مباشر.