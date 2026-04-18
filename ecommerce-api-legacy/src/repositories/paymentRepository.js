const db = require('../database');

async function create({ enrollmentId, amount, status }) {
    const { lastID } = await db.run(
        'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
        [enrollmentId, amount, status]
    );
    return { id: lastID, enrollmentId, amount, status };
}

module.exports = { create };
