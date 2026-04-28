from flask import Flask, render_template, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime

app = Flask(__name__)

# ─── MongoDB Connection ───────────────────────────────────────────────────────
try:
    client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
    client.server_info()
    db = client['plantation_db']
    USE_MOCK = False
    print("Connected to MongoDB")
except Exception as e:
    print(f"MongoDB not available, using in-memory store: {e}")
    USE_MOCK = True

# ─── Seed Data ───────────────────────────────────────────────────────────────
SEED_HARVESTS = [
    {"crop_type": "rubber",      "date": "2025-01-05", "quantity_kg": 120.5, "grade": "RSS1",       "notes": "Morning tap"},
    {"crop_type": "rubber",      "date": "2025-01-06", "quantity_kg": 98.0,  "grade": "RSS2",       "notes": ""},
    {"crop_type": "cardamom",    "date": "2025-02-10", "quantity_kg": 45.0,  "grade": "Bold",       "notes": "Second harvest"},
    {"crop_type": "black_pepper","date": "2025-03-15", "quantity_kg": 200.0, "grade": "Garbled",    "notes": "Annual harvest"},
    {"crop_type": "nutmeg",      "date": "2025-03-20", "quantity_kg": 30.0,  "grade": "A",          "notes": ""},
    {"crop_type": "rubber",      "date": "2025-03-22", "quantity_kg": 135.0, "grade": "RSS1",       "notes": ""},
    {"crop_type": "clove",       "date": "2025-04-01", "quantity_kg": 60.0,  "grade": "Premium",    "notes": "Seasonal"},
    {"crop_type": "cardamom",    "date": "2025-04-05", "quantity_kg": 38.0,  "grade": "Extra Bold", "notes": ""},
    {"crop_type": "turmeric",    "date": "2025-04-10", "quantity_kg": 150.0, "grade": "Finger",     "notes": "Annual"},
    {"crop_type": "rubber",      "date": "2025-04-15", "quantity_kg": 110.0, "grade": "RSS1",       "notes": ""},
]
SEED_SALES = [
    {"crop_type": "rubber",      "date": "2025-01-10", "quantity_kg": 100.0, "price_per_kg": 185.0,  "dealer": "Kerala Rubber Co.",         "grade": "RSS1"},
    {"crop_type": "cardamom",    "date": "2025-02-15", "quantity_kg": 40.0,  "price_per_kg": 1200.0, "dealer": "Spice Board",                "grade": "Bold"},
    {"crop_type": "black_pepper","date": "2025-03-18", "quantity_kg": 180.0, "price_per_kg": 650.0,  "dealer": "Malabar Exports",            "grade": "Garbled"},
    {"crop_type": "rubber",      "date": "2025-03-25", "quantity_kg": 130.0, "price_per_kg": 190.0,  "dealer": "Kerala Rubber Co.",         "grade": "RSS1"},
    {"crop_type": "clove",       "date": "2025-04-05", "quantity_kg": 55.0,  "price_per_kg": 900.0,  "dealer": "Spice Board",                "grade": "Premium"},
    {"crop_type": "rubber",      "date": "2025-04-18", "quantity_kg": 105.0, "price_per_kg": 192.0,  "dealer": "Thiruvananthapuram Traders", "grade": "RSS1"},
]
SEED_FERTILIZERS = [
    {"crop_type": "rubber",      "date": "2025-01-15", "fertilizer_name": "Urea",            "quantity_kg": 50.0,  "area_acres": 2.5, "notes": "Pre-monsoon application", "next_scheduled": "2026-01-15"},
    {"crop_type": "cardamom",    "date": "2025-02-01", "fertilizer_name": "NPK 15-15-15",    "quantity_kg": 30.0,  "area_acres": 1.0, "notes": "",                         "next_scheduled": "2026-05-01"},
    {"crop_type": "black_pepper","date": "2025-03-01", "fertilizer_name": "Organic Compost", "quantity_kg": 100.0, "area_acres": 3.0, "notes": "Annual application",       "next_scheduled": "2026-03-01"},
]

# ─── In-memory fallback ───────────────────────────────────────────────────────
_counter = [9000]
def new_id():
    _counter[0] += 1
    return str(_counter[0])

def make_mock(seeds):
    out = []
    for s in seeds:
        row = dict(s)
        row['_id'] = new_id()
        out.append(row)
    return out

mock_harvests    = make_mock(SEED_HARVESTS)
mock_sales       = make_mock(SEED_SALES)
mock_fertilizers = make_mock(SEED_FERTILIZERS)

# ─── Seed MongoDB on first run ────────────────────────────────────────────────
if not USE_MOCK:
    if db.harvests.count_documents({}) == 0:
        db.harvests.insert_many([dict(s) for s in SEED_HARVESTS])
        print("Seeded harvests collection")
    if db.sales.count_documents({}) == 0:
        db.sales.insert_many([dict(s) for s in SEED_SALES])
        print("Seeded sales collection")
    if db.fertilizers.count_documents({}) == 0:
        db.fertilizers.insert_many([dict(s) for s in SEED_FERTILIZERS])
        print("Seeded fertilizers collection")

# ─── Helpers ─────────────────────────────────────────────────────────────────
def serialize(doc):
    if doc is None:
        return None
    doc = dict(doc)
    if '_id' in doc and isinstance(doc['_id'], ObjectId):
        doc['_id'] = str(doc['_id'])
    return doc

CROP_GRADES = {
    "rubber":       ["RSS1", "RSS2", "RSS3", "RSS4", "Lump"],
    "cardamom":     ["Extra Bold", "Bold", "Medium", "Small"],
    "black_pepper": ["Garbled", "Ungarbled", "Green"],
    "turmeric":     ["Finger", "Bulb"],
    "ginger":       ["Fresh", "Dried"],
    "nutmeg":       ["A", "B", "C"],
    "clove":        ["Premium", "Standard","second"],
}

# ─── Routes ──────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

# ── HARVESTS ──
@app.route('/api/harvests', methods=['GET'])
def get_harvests():
    if USE_MOCK:
        return jsonify(sorted(mock_harvests, key=lambda x: x['date'], reverse=True))
    return jsonify([serialize(d) for d in db.harvests.find().sort('date', -1)])

@app.route('/api/harvests', methods=['POST'])
def add_harvest():
    data = request.json
    data['created_at'] = datetime.now().isoformat()
    if USE_MOCK:
        data['_id'] = new_id()
        mock_harvests.append(data)
        return jsonify({"success": True, "id": data['_id']})
    result = db.harvests.insert_one(data)
    return jsonify({"success": True, "id": str(result.inserted_id)})

@app.route('/api/harvests/<id>', methods=['PUT'])
def update_harvest(id):
    data = request.json
    data.pop('_id', None)
    if USE_MOCK:
        for i, h in enumerate(mock_harvests):
            if h['_id'] == id:
                mock_harvests[i].update(data)
                return jsonify({"success": True})
        return jsonify({"success": False}), 404
    db.harvests.update_one({'_id': ObjectId(id)}, {'$set': data})
    return jsonify({"success": True})

@app.route('/api/harvests/<id>', methods=['DELETE'])
def delete_harvest(id):
    global mock_harvests
    if USE_MOCK:
        mock_harvests = [h for h in mock_harvests if h['_id'] != id]
        return jsonify({"success": True})
    db.harvests.delete_one({'_id': ObjectId(id)})
    return jsonify({"success": True})

# ── SALES ──
@app.route('/api/sales', methods=['GET'])
def get_sales():
    if USE_MOCK:
        return jsonify(sorted(mock_sales, key=lambda x: x['date'], reverse=True))
    return jsonify([serialize(d) for d in db.sales.find().sort('date', -1)])

@app.route('/api/sales', methods=['POST'])
def add_sale():
    data = request.json
    data['created_at'] = datetime.now().isoformat()
    if USE_MOCK:
        data['_id'] = new_id()
        mock_sales.append(data)
        return jsonify({"success": True, "id": data['_id']})
    result = db.sales.insert_one(data)
    return jsonify({"success": True, "id": str(result.inserted_id)})

@app.route('/api/sales/<id>', methods=['PUT'])
def update_sale(id):
    data = request.json
    data.pop('_id', None)
    if USE_MOCK:
        for i, s in enumerate(mock_sales):
            if s['_id'] == id:
                mock_sales[i].update(data)
                return jsonify({"success": True})
        return jsonify({"success": False}), 404
    db.sales.update_one({'_id': ObjectId(id)}, {'$set': data})
    return jsonify({"success": True})

@app.route('/api/sales/<id>', methods=['DELETE'])
def delete_sale(id):
    global mock_sales
    if USE_MOCK:
        mock_sales = [s for s in mock_sales if s['_id'] != id]
        return jsonify({"success": True})
    db.sales.delete_one({'_id': ObjectId(id)})
    return jsonify({"success": True})

# ── FERTILIZERS ──
@app.route('/api/fertilizers', methods=['GET'])
def get_fertilizers():
    if USE_MOCK:
        return jsonify(sorted(mock_fertilizers, key=lambda x: x['date'], reverse=True))
    return jsonify([serialize(d) for d in db.fertilizers.find().sort('date', -1)])

@app.route('/api/fertilizers', methods=['POST'])
def add_fertilizer():
    data = request.json
    data['created_at'] = datetime.now().isoformat()
    if USE_MOCK:
        data['_id'] = new_id()
        mock_fertilizers.append(data)
        return jsonify({"success": True, "id": data['_id']})
    result = db.fertilizers.insert_one(data)
    return jsonify({"success": True, "id": str(result.inserted_id)})

@app.route('/api/fertilizers/<id>', methods=['PUT'])
def update_fertilizer(id):
    data = request.json
    data.pop('_id', None)
    if USE_MOCK:
        for i, f in enumerate(mock_fertilizers):
            if f['_id'] == id:
                mock_fertilizers[i].update(data)
                return jsonify({"success": True})
        return jsonify({"success": False}), 404
    db.fertilizers.update_one({'_id': ObjectId(id)}, {'$set': data})
    return jsonify({"success": True})

@app.route('/api/fertilizers/<id>', methods=['DELETE'])
def delete_fertilizer(id):
    global mock_fertilizers
    if USE_MOCK:
        mock_fertilizers = [f for f in mock_fertilizers if f['_id'] != id]
        return jsonify({"success": True})
    db.fertilizers.delete_one({'_id': ObjectId(id)})
    return jsonify({"success": True})

# ── HARVEST TREND REPORT ──
@app.route('/api/report/harvest-trend', methods=['GET'])
def harvest_trend_report():
    if USE_MOCK:
        from collections import defaultdict
        monthly = defaultdict(lambda: defaultdict(float))
        for h in mock_harvests:
            monthly[h['date'][:7]][h['crop_type']] += float(h.get('quantity_kg', 0))
        price_agg = defaultdict(list)
        for s in mock_sales:
            price_agg[(s['crop_type'], s.get('grade',''))].append(float(s.get('price_per_kg', 0)))
        monthly_data = [
            {"month": m, "crop_type": c, "total_qty": round(q, 2)}
            for m in sorted(monthly) for c, q in monthly[m].items()
        ]
        grade_prices = [
            {"crop_type": k[0], "grade": k[1], "avg_price": round(sum(v)/len(v), 2)}
            for k, v in price_agg.items()
        ]
        return jsonify({"monthly_harvest": monthly_data, "grade_avg_prices": grade_prices})

    pipeline_monthly = [
        {"$addFields": {"month": {"$substr": ["$date", 0, 7]}}},
        {"$group": {"_id": {"month": "$month", "crop_type": "$crop_type"}, "total_qty": {"$sum": "$quantity_kg"}}},
        {"$sort": {"_id.month": 1}},
        {"$project": {"_id": 0, "month": "$_id.month", "crop_type": "$_id.crop_type", "total_qty": 1}}
    ]
    pipeline_prices = [
        {"$group": {"_id": {"crop_type": "$crop_type", "grade": "$grade"}, "avg_price": {"$avg": "$price_per_kg"}}},
        {"$sort": {"_id.crop_type": 1}},
        {"$project": {"_id": 0, "crop_type": "$_id.crop_type", "grade": "$_id.grade", "avg_price": {"$round": ["$avg_price", 2]}}}
    ]
    return jsonify({
        "monthly_harvest": list(db.harvests.aggregate(pipeline_monthly)),
        "grade_avg_prices": list(db.sales.aggregate(pipeline_prices))
    })

# ── STATS ──
@app.route('/api/stats')
def get_stats():
    today = datetime.now().strftime('%Y-%m-%d')
    if USE_MOCK:
        return jsonify({
            "total_harvests": len(mock_harvests),
            "total_sales": len(mock_sales),
            "total_harvest_kg": round(sum(float(h.get('quantity_kg',0)) for h in mock_harvests), 2),
            "total_revenue": round(sum(float(s.get('quantity_kg',0)) * float(s.get('price_per_kg',0)) for s in mock_sales), 2),
            "pending_fertilizers": len([f for f in mock_fertilizers if (f.get('next_scheduled') or '') >= today])
        })
    h = list(db.harvests.aggregate([{"$group": {"_id": None, "total": {"$sum": "$quantity_kg"}, "count": {"$sum": 1}}}]))
    s = list(db.sales.aggregate([{"$group": {"_id": None, "revenue": {"$sum": {"$multiply": ["$quantity_kg", "$price_per_kg"]}}, "count": {"$sum": 1}}}]))
    return jsonify({
        "total_harvests": h[0]['count'] if h else 0,
        "total_sales": s[0]['count'] if s else 0,
        "total_harvest_kg": round(h[0]['total'], 2) if h else 0,
        "total_revenue": round(s[0]['revenue'], 2) if s else 0,
        "pending_fertilizers": db.fertilizers.count_documents({"next_scheduled": {"$gte": today}})
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=False)
