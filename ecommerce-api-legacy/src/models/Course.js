function toDict(course) {
    return { id: course.id, title: course.title, price: course.price, active: !!course.active };
}

module.exports = { toDict };
