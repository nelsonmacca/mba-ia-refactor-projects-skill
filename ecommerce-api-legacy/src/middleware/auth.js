const jwt    = require('jsonwebtoken');
const config = require('../config');

// Stub: verifies a signed JWT carrying { admin: true }.
// Remaining work: add POST /api/auth/login to issue tokens for production use.
function requireAdmin(req, res, next) {
    const header = req.headers['authorization'];
    if (!header || !header.startsWith('Bearer ')) {
        return res.status(401).json({ error: 'Authorization header required' });
    }
    try {
        const payload = jwt.verify(header.slice(7), config.jwtSecret);
        if (!payload.admin) return res.status(403).json({ error: 'Admin access required' });
        req.user = payload;
        next();
    } catch {
        res.status(401).json({ error: 'Invalid or expired token' });
    }
}

module.exports = { requireAdmin };
