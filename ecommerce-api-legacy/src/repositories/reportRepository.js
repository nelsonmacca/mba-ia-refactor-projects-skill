const db = require('../database');

// Single JOIN replaces the O(N×M×2) nested-callback query loop from the legacy handler
function getFinancialData() {
    return db.all(`
        SELECT
            c.id    AS course_id,
            c.title AS course_title,
            u.name  AS student_name,
            COALESCE(p.amount, 0) AS paid,
            p.status
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id    = c.id
        LEFT JOIN users       u ON u.id           = e.user_id
        LEFT JOIN payments    p ON p.enrollment_id = e.id
        ORDER BY c.id
    `);
}

module.exports = { getFinancialData };
