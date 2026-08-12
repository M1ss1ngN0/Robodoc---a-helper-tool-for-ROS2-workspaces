from setuptools import setup

package_name = 'robot_controller'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Saksham',
    maintainer_email='you@example.com',
    description='Differential-drive controller node for the demo robot.',
    license='MIT',
    entry_points={
        'console_scripts': [
            'controller = robot_controller.controller:main',
        ],
    },
)
