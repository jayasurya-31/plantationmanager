# 🌿 Plantation Manager — High Ranges Kerala

A full-stack crop inventory system for rubber & spice plantation owners.

## Tech Stack
- **Backend**: Python + Flask
- **Database**: MongoDB (falls back to in-memory mock data if MongoDB is not running)
- **Frontend**: Tailwind CSS + Chart.js

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. (Optional) Start MongoDB
```bash
mongod --dbpath /data/db
```
> If MongoDB is not running, the app uses seeded mock data automatically.

### 3. Run the app
```bash
python app.py
```
Open http://localhost:5000 in your browser.

## Features

### CRUD Operations
- **Harvests**: Log daily rubber sheet production and spice harvests with crop type, grade, quantity
- **Sales**: Record sales to dealers with price per kg and automatic total calculation
- **Fertilizers**: Track fertilizer application schedules with next-due dates

### Crop Support
| Crop | Harvest Frequency |
|------|------------------|
| Rubber | Daily tapping |
| Cardamom | 4–8 times/year |
| Black Pepper | Annual |
| Turmeric/Ginger | Annual |
| Nutmeg | Daily |
| Clove | Seasonal |

### Reports
- **Harvest Trend Report**: Monthly totals per crop using MongoDB `$group` + `$sum`
- **Average Market Price by Grade**: Using MongoDB `$avg` aggregation
- Visual bar charts (stacked & horizontal)

## MongoDB Document Structure (NoSQL — no joins)

```json
// Harvest document (nested, no foreign keys)
{
  "_id": ObjectId,
  "crop_type": "rubber",
  "date": "2025-04-15",
  "quantity_kg": 120.5,
  "grade": "RSS1",
  "notes": "Morning tap",
  "created_at": "2025-04-15T08:00:00"
}

// Sale document
{
  "_id": ObjectId,
  "crop_type": "cardamom",
  "date": "2025-04-16",
  "quantity_kg": 40.0,
  "price_per_kg": 1200.0,
  "grade": "Bold",
  "dealer": "Spice Board",
  "created_at": "2025-04-16T10:00:00"
}

// Fertilizer document
{
  "_id": ObjectId,
  "crop_type": "rubber",
  "date": "2025-01-15",
  "fertilizer_name": "Urea",
  "quantity_kg": 50.0,
  "area_acres": 2.5,
  "next_scheduled": "2025-04-15",
  "notes": "Pre-monsoon application"
}
```

## Aggregation Pipelines Used

### Monthly Harvest Trend
```javascript
db.harvests.aggregate([
  { $addFields: { month: { $substr: ["$date", 0, 7] } } },
  { $group: { _id: { month: "$month", crop_type: "$crop_type" }, total_qty: { $sum: "$quantity_kg" } } },
  { $sort: { "_id.month": 1 } },
  { $project: { _id: 0, month: "$_id.month", crop_type: "$_id.crop_type", total_qty: 1 } }
])
```

### Average Price by Grade
```javascript
db.sales.aggregate([
  { $group: { _id: { crop_type: "$crop_type", grade: "$grade" }, avg_price: { $avg: "$price_per_kg" } } },
  { $sort: { "_id.crop_type": 1 } },
  { $project: { _id: 0, crop_type: "$_id.crop_type", grade: "$_id.grade", avg_price: { $round: ["$avg_price", 2] } } }
])
```
