# SPDX-FileCopyrightText: 2026 Sota Ito
# SPDX-License-Identifier: BSD-3-Clause
from setuptools import find_packages, setup

package_name = 'pomodoro_timer'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='souta',
    maintainer_email='s25c1005ev@chibatech.ac.jp',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
	'pomodoro_node = pomodoro_timer.pomodoro_node:main',
        ],
    },
)
