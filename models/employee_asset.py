from odoo import models, fields, api
from odoo.exceptions import ValidationError


class EmployeeAssetAllocation(models.Model):
    _name = 'employee.asset.allocation'
    _description = 'Employee Asset Allocation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string="Reference",
        default='New',
        tracking=True
    )

    equipment_id = fields.Many2one(
        'maintenance.equipment',
        string='Equipment',
        tracking=True
    )

    stock_qty = fields.Integer(
        string="Stock Quantity",
        default=1
    )

    used_by = fields.Selection([
        ('department', 'Department'),
        ('employee', 'Employee'),
        ('other', 'Other')
    ], string="Used By",
        default='employee',
        tracking=True)

    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee'
    )

    department_id = fields.Many2one(
        'hr.department',
        string='Department'
    )

    other = fields.Char(
        string='Other'
    )

    allocation_date = fields.Date(
        string="Allocation Date"
    )

    assigned_date = fields.Date(
        string="Assigned Date"
    )

    scrap_date = fields.Date(
        string="Scrap Date"
    )

    location_id = fields.Many2one(
        'stock.location',
        string="Used In Location"
    )

    picking_id = fields.Many2one(
        'stock.picking',
        string="Inventory Transfer"
    )

    quantity_available = fields.Integer(
        string="Available Stock",
        compute="_compute_stock"
    )

    remarks = fields.Text(
        string="Remarks"
    )

    # ****

    product_id = fields.Many2one(
        'product.product',
        string="Product"
    )

    category_id = fields.Many2one(
        'maintenance.equipment.category',
        string="Equipment Category"
    )

    vendor_id = fields.Many2one(
        'res.partner',
        string="Vendor"
    )

    model_no = fields.Char(
        string="Model"
    )

    serial_no = fields.Char(
        string="Serial Number"
    )

    cost = fields.Float(
        string="Cost"
    )

    effective_date = fields.Date(
        string="Effective Date"
    )

    warranty_date = fields.Date(
        string="Warranty Expiration Date"
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('dept_alloc', 'Dept Allocation'),
        ('emp_alloc', 'Employee Allocation'),
        ('done', 'Done'),
        ('reject', 'Rejected'),
        ('scrap', 'Scrapped')
    ],
        string="Status",
        default='draft',
        tracking=True
    )

    @api.onchange('employee_id')
    def _onchange_employee(self):
        if self.employee_id:
            self.department_id = self.employee_id.department_id.id

    def action_dept_allocate(self):
        self.state = 'dept_alloc'

    # BUTTON ACTIONS

    def action_emp_allocate(self):

        self.ensure_one()

        if not self.product_id:
            raise ValidationError("Please select product.")

        picking_type = self.env['stock.picking.type'].search([
            ('name', '=', 'Employee Asset Allocation')
        ], limit=1)

        if not picking_type:
            raise ValidationError(
                "Operation Type not found."
            )

        stock_picking = self.env['stock.picking'].create({

            'picking_type_id': picking_type.id,

            'location_id': picking_type.default_location_src_id.id,

            'location_dest_id': picking_type.default_location_dest_id.id,

            'origin': self.name,
        })

        self.env['stock.move'].create({

            'product_id': self.product_id.id,

            'product_uom_qty': 1,

            'product_uom': self.product_id.uom_id.id,

            'picking_id': stock_picking.id,

            'location_id':
                picking_type.default_location_src_id.id,

            'location_dest_id':
                picking_type.default_location_dest_id.id,
        })

        stock_picking.action_confirm()
        stock_picking.action_assign()

        # IMPORTANT FOR ODOO 19
        for move in stock_picking.move_ids:
            move.quantity = move.product_uom_qty

        stock_picking.button_validate()
        self.picking_id = stock_picking.id

        self.state = 'emp_alloc'

    def action_done(self):
        self.state = 'done'

    def action_reject(self):

        self.ensure_one()

        if not self.product_id:
            raise ValidationError("No product found.")

        picking_type = self.env['stock.picking.type'].search([
            ('name', '=', 'Employee Asset Allocation')
        ], limit=1)

        if not picking_type:
            raise ValidationError(
                "Operation Type not found."
            )

        return_picking = self.env['stock.picking'].create({

            'picking_type_id': picking_type.id,

            'location_id':
                picking_type.default_location_dest_id.id,

            'location_dest_id':
                picking_type.default_location_src_id.id,

            'origin': self.name + ' Return',
        })

        self.env['stock.move'].create({

            'product_id': self.product_id.id,

            'product_uom_qty': 1,

            'product_uom': self.product_id.uom_id.id,

            'picking_id': return_picking.id,

            'location_id':
                picking_type.default_location_dest_id.id,

            'location_dest_id':
                picking_type.default_location_src_id.id,
        })

        return_picking.action_confirm()
        return_picking.action_assign()

        for move in return_picking.move_ids:
            move.quantity = move.product_uom_qty

        return_picking.button_validate()

        self.state = 'reject'

    def action_scrap(self):

        self.ensure_one()

        if not self.product_id:
            raise ValidationError("No product found.")

        scrap_location = self.env['stock.location'].search([
            ('usage', '=', 'inventory')
        ], limit=1)

        if not scrap_location:
            raise ValidationError(
                "No scrap location found."
            )

        source_location = self.location_id

        if not source_location:
            source_location = self.env.ref(
                'stock.stock_location_stock'
            )

        scrap_picking = self.env['stock.picking'].create({

            'picking_type_id':
                self.env['stock.picking.type'].search([
                    ('code', '=', 'internal')
                ], limit=1).id,

            'location_id': source_location.id,

            'location_dest_id': scrap_location.id,

            'origin': self.name + ' Scrap',
        })

        self.env['stock.move'].create({

            'product_id': self.product_id.id,

            'product_uom_qty': 1,

            'product_uom': self.product_id.uom_id.id,

            'picking_id': scrap_picking.id,

            'location_id': source_location.id,

            'location_dest_id': scrap_location.id,
        })

        scrap_picking.action_confirm()
        scrap_picking.action_assign()

        for move in scrap_picking.move_ids:
            move.quantity = move.product_uom_qty

        scrap_picking.button_validate()

        self.state = 'scrap'

    @api.depends('stock_qty')
    def _compute_stock(self):

        for rec in self:
            rec.quantity_available = rec.stock_qty

    #     *****
    @api.onchange('equipment_id')
    def _onchange_equipment(self):

        for rec in self:

            if rec.equipment_id:

                rec.category_id = rec.equipment_id.category_id

                product = self.env['product.product'].search([
                    ('name', '=', rec.equipment_id.name)
                ], limit=1)

                rec.product_id = product

                if product:
                    rec.cost = product.standard_price
