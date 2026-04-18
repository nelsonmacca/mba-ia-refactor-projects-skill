require('dotenv').config();
const express = require('express');
const config  = require('./config');
const { initDb } = require('./database');
const checkoutRoutes = require('./routes/checkout');
const reportRoutes   = require('./routes/report');
const userRoutes     = require('./routes/users');

const app = express();
app.use(express.json());

async function start() {
    await initDb(config.dbPath);

    app.use('/api', checkoutRoutes);
    app.use('/api', reportRoutes);
    app.use('/api', userRoutes);

    app.listen(config.port, () => {
        console.log(`LMS API running on port ${config.port}`);
    });
}

start().catch(err => {
    console.error('Failed to start:', err.message);
    process.exit(1);
});
