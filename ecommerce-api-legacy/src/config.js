function requireEnv(name) {
    const val = process.env[name];
    if (!val) throw new Error(`Missing required environment variable: ${name}`);
    return val;
}

module.exports = {
    port:              parseInt(process.env.PORT || '3000', 10),
    dbPath:            process.env.DB_PATH || './data/app.db',
    paymentGatewayKey: requireEnv('PAYMENT_GATEWAY_KEY'),
    jwtSecret:         requireEnv('JWT_SECRET'),
};
