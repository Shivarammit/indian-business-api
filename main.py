from fastapi import FastAPI, Query
from dotenv import load_dotenv
import psycopg2
import os

load_dotenv()

app = FastAPI(
    title="Indian Business Data API",
    description="Search Indian businesses by city, category and pincode",
    version="1.0.0"
)

def get_db():
    return psycopg2.connect(os.getenv("DATABASE_URL"))

@app.get("/")
def root():
    return {
        "message": "Indian Business Data API",
        "endpoints": ["/search", "/cities", "/categories", "/stats"]
    }

@app.get("/search")
def search(
    city: str = Query(None, description="City name e.g. Chennai"),
    category: str = Query(None, description="Category e.g. restaurants"),
    pincode: str = Query(None, description="6 digit pincode"),
    limit: int = Query(20, le=100, description="Max results, up to 100")
):
    conn = get_db()
    cur = conn.cursor()

    query = """
        SELECT name, category, city, pincode, phone, address, rating, source
        FROM businesses WHERE 1=1
    """
    params = []

    if city:
        query += " AND LOWER(city) = LOWER(%s)"
        params.append(city)
    if category:
        query += " AND LOWER(category) LIKE LOWER(%s)"
        params.append(f"%{category}%")
    if pincode:
        query += " AND pincode = %s"
        params.append(pincode)

    query += " LIMIT %s"
    params.append(limit)

    cur.execute(query, params)
    rows = cur.fetchall()
    keys = ["name", "category", "city", "pincode", "phone", "address", "rating", "source"]

    cur.close()
    conn.close()

    return {
        "count": len(rows),
        "results": [dict(zip(keys, r)) for r in rows]
    }

@app.get("/cities")
def list_cities():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT city FROM businesses ORDER BY city")
    cities = [r[0] for r in cur.fetchall()]
    cur.close()
    conn.close()
    return {"cities": cities}

@app.get("/categories")
def list_categories():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM businesses ORDER BY category")
    categories = [r[0] for r in cur.fetchall()]
    cur.close()
    conn.close()
    return {"categories": categories}

@app.get("/stats")
def stats():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM businesses")
    total = cur.fetchone()[0]
    cur.execute("SELECT city, COUNT(*) FROM businesses GROUP BY city ORDER BY COUNT(*) DESC")
    by_city = {r[0]: r[1] for r in cur.fetchall()}
    cur.close()
    conn.close()
    return {
        "total_records": total,
        "by_city": by_city
    }