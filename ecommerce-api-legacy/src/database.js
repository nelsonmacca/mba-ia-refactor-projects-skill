const sqlite3 = require('sqlite3').verbose();
const path    = require('path');
const fs      = require('fs');
const { hashPassword } = require('./models/User');

let db;

function run(sql, params = []) {
    return new Promise((resolve, reject) => {
        db.run(sql, params, function (err) {
            if (err) reject(err);
            else resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
}

function get(sql, params = []) {
    return new Promise((resolve, reject) => {
        db.get(sql, params, (err, row) => {
            if (err) reject(err);
            else resolve(row || null);
        });
    });
}

function all(sql, params = []) {
    return new Promise((resolve, reject) => {
        db.all(sql, params, (err, rows) => {
            if (err) reject(err);
            else resolve(rows || []);
        });
    });
}

async function initDb(dbPath) {
    const dir = path.dirname(path.resolve(dbPath));
    if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });

    db = new sqlite3.Database(dbPath);

    // SQLite disables FK enforcement by default; must be set per connection
    await run('PRAGMA foreign_keys = ON');

    await run(`CREATE TABLE IF NOT EXISTS users (
        id    INTEGER PRIMARY KEY AUTOINCREMENT,
        name  TEXT    NOT NULL,
        email TEXT    NOT NULL UNIQUE,
        pass  TEXT    NOT NULL
    )`);
    await run(`CREATE TABLE IF NOT EXISTS courses (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        title  TEXT    NOT NULL,
        price  REAL    NOT NULL,
        active INTEGER NOT NULL DEFAULT 1
    )`);
    await run(`CREATE TABLE IF NOT EXISTS enrollments (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        course_id INTEGER NOT NULL REFERENCES courses(id)
    )`);
    await run(`CREATE TABLE IF NOT EXISTS payments (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        enrollment_id INTEGER NOT NULL REFERENCES enrollments(id) ON DELETE CASCADE,
        amount        REAL    NOT NULL,
        status        TEXT    NOT NULL
    )`);
    await run(`CREATE TABLE IF NOT EXISTS audit_logs (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        action     TEXT    NOT NULL,
        created_at DATETIME DEFAULT (datetime('now'))
    )`);

    await seedIfEmpty();
}

async function seedIfEmpty() {
    const existing = await get('SELECT id FROM users LIMIT 1');
    if (existing) return;

    await run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        ['Leonan', 'leonan@fullcycle.com.br', hashPassword('123456')]);

    const { lastID: course1Id } = await run(
        'INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
        ['Clean Architecture', 997.00, 1]);
    await run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
        ['Docker', 497.00, 1]);

    const user = await get('SELECT id FROM users WHERE email = ?', ['leonan@fullcycle.com.br']);
    const { lastID: enrId } = await run(
        'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
        [user.id, course1Id]);
    await run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
        [enrId, 997.00, 'PAID']);
}

module.exports = { initDb, run, get, all };
