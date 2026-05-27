{
    'name': 'Employee Asset Allocation',
    'version': '1.0',
    'summary': 'Employee Asset Allocation Management',
    'author': 'Bikram',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'hr',
        'maintenance',
        'mail',
        'stock',
    ],

    'data': [

        'security/employee_asset_groups.xml',

        'security/ir.model.access.csv',

        'views/employee_asset_views.xml',
    ],

    'installable': True,
    'application': True,
}
