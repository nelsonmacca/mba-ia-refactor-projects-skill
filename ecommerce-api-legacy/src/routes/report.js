const express  = require('express');
const { financialReport } = require('../controllers/reportController');
const { requireAdmin }    = require('../middleware/auth');

const router = express.Router();
router.get('/admin/financial-report', requireAdmin, financialReport);

module.exports = router;
