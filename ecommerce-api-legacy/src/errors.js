class NotFoundError extends Error {
    constructor(msg) { super(msg); this.name = 'NotFoundError'; }
}

class PaymentDeniedError extends Error {
    constructor() { super('Pagamento recusado'); this.name = 'PaymentDeniedError'; }
}

module.exports = { NotFoundError, PaymentDeniedError };
