const db = require('../database');

function findByEmail(email) {
    return db.get('SELECT * FROM users WHERE email = ?', [email]);
}

function findById(id) {
    return db.get('SELECT * FROM users WHERE id = ?', [id]);
}

async function create({ name, email, password }) {
    const { lastID } = await db.run(
        'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        [name, email, password]
    );
    return findById(lastID);
}

async function deleteById(id) {
    const { changes } = await db.run('DELETE FROM users WHERE id = ?', [id]);
    return changes > 0;
}

module.exports = { findByEmail, findById, create, deleteById };
