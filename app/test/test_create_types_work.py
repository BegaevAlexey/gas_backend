# add_work_types.py
import csv
import sys
import argparse
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import TypeWork

def add_single_type(name: str, db: Session):
    existing = db.query(TypeWork).filter(TypeWork.name == name).first()
    if existing:
        print(f"⚠️ Тип работ '{name}' уже существует (id={existing.id}), пропускаем.")
        return False

    new_type = TypeWork(name=name)
    db.add(new_type)
    print(f"✅ Добавлен тип работ: '{name}'")
    return True

def add_from_csv(path: str, db: Session):
    added_count = 0
    skipped_count = 0

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or not row[0].strip():
                continue
            name = row[0].strip()
            if add_single_type(name, db):
                added_count += 1
            else:
                skipped_count += 1

    return added_count, skipped_count

def main():
    parser = argparse.ArgumentParser(description="Добавление типов работ в справочник")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--name", type=str, help="Один тип работ (например, 'Штукатурка стен')")
    group.add_argument("--csv", type=str, help="CSV‑файл с одним столбцом: названия типов работ")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.name:
            added = add_single_type(args.name, db)
            if added:
                db.commit()
                print("Изменения сохранены.")
            else:
                db.rollback()

        elif args.csv:
            added_count, skipped_count = add_from_csv(args.csv, db)
            db.commit()
            print(f"\nГотово: добавлено {added_count}, пропущено (уже есть) {skipped_count}")

    except Exception as e:
        db.rollback()
        print(f"❌ Ошибка: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    main()