const reportService = require('../services/reportService');

async function financialReport(req, res) {
    try {
        const report = await reportService.getFinancialReport();
        res.json(report);
    } catch (err) {
        console.error('Financial report error:', err);
        res.status(500).send('Erro DB');
    }
}

module.exports = { financialReport };
