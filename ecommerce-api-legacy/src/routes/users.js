const express  = require('express');
const { deleteUser } = require('../controllers/userController');
const { requireAdmin } = require('../middleware/auth');

const router = express.Router();
router.delete('/users/:id', requireAdmin, deleteUser);

module.exports = router;
