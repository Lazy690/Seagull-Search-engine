import sqlite3 as sq

def clean_database(db_path="crawler.db"):
    conn = sq.connect(db_path)
    c = conn.cursor()

    # 1. Nullify HTML for pages that are already indexed
    # For example, suppose you have a column `indexed` = 1 when indexed
    c.execute("UPDATE raw_doc SET html = NULL WHERE status = 'indexed'")
    print(f"Marked HTML as NULL for already indexed pages.")

    conn.commit()

    # 2. Optional: run VACUUM to shrink the DB file
    print("Running VACUUM to reclaim disk space...")
    c.execute("VACUUM")
    print("VACUUM completed.")

    conn.close()
    print("Database cleaning finished.")

if __name__ == "__main__":
    input("Make sure the crawler and indexer are NOT running. Press Enter to continue...")
    clean_database()
