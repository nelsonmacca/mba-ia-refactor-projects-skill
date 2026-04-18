const checkoutService = require('../services/checkoutService');
const { NotFoundError, PaymentDeniedError } = require('../errors');

async function checkout(req, res) {
    const { usr: userName, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body;
    if (!userName || !email || !courseId || !cardNumber) {
        return res.status(400).send('Bad Request');
    }
    try {
        const result = await checkoutService.processCheckout({ userName, email, password, courseId, cardNumber });
        res.status(200).json({ msg: 'Sucesso', enrollment_id: result.enrollmentId });
    } catch (err) {
        if (err instanceof NotFoundError)      return res.status(404).send(err.message);
        if (err instanceof PaymentDeniedError) return res.status(400).send(err.message);
        console.error('Checkout error:', err);
        res.status(500).send('Erro interno');
    }
}

module.exports = { checkout };
