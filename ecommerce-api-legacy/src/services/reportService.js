const reportRepo = require('../repositories/reportRepository');

async function getFinancialReport() {
    const rows = await reportRepo.getFinancialData();

    const courseMap = new Map();
    for (const row of rows) {
        if (!courseMap.has(row.course_id)) {
            courseMap.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        const entry = courseMap.get(row.course_id);
        if (row.student_name) {
            if (row.status === 'PAID') entry.revenue += row.paid;
            entry.students.push({ student: row.student_name, paid: row.paid });
        }
    }
    return Array.from(courseMap.values());
}

module.exports = { getFinancialReport };
