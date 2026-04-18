const userRepo = require('../repositories/userRepository');

async function deleteUser(req, res) {
    const id = parseInt(req.params.id, 10);
    try {
        const deleted = await userRepo.deleteById(id);
        if (!deleted) return res.status(404).send('Usuário não encontrado');
        res.send('Usuário deletado com sucesso');
    } catch (err) {
        console.error('Delete user error:', err);
        res.status(500).send('Erro interno');
    }
}

module.exports = { deleteUser };
