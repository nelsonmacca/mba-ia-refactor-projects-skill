const userRepo       = require('../repositories/userRepository');
const courseRepo     = require('../repositories/courseRepository');
const enrollmentRepo = require('../repositories/enrollmentRepository');
const paymentRepo    = require('../repositories/paymentRepository');
const auditRepo      = require('../repositories/auditRepository');
const { hashPassword } = require('../models/User');
const { NotFoundError, PaymentDeniedError } = require('../errors');

async function processCheckout({ userName, email, password, courseId, cardNumber }) {
    const course = await courseRepo.findActiveById(courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const paymentStatus = cardNumber.startsWith('4') ? 'PAID' : 'DENIED';
    if (paymentStatus === 'DENIED') throw new PaymentDeniedError();

    let user = await userRepo.findByEmail(email);
    if (!user) {
        user = await userRepo.create({
            name: userName,
            email,
            password: hashPassword(password || '123456'),
        });
    }

    const enrollment = await enrollmentRepo.create({ userId: user.id, courseId: course.id });
    await paymentRepo.create({ enrollmentId: enrollment.id, amount: course.price, status: paymentStatus });
    await auditRepo.log(`Checkout curso ${course.id} por ${user.id}`);

    return { enrollmentId: enrollment.id };
}

module.exports = { processCheckout };
