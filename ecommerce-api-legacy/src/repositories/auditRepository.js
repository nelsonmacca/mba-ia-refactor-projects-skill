const db = require('../database');

function log(action) {
    return db.run('INSERT INTO audit_logs (action) VALUES (?)', [action]);
}

module.exports = { log };
