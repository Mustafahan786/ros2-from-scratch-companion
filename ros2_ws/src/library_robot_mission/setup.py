from glob import glob

from setuptools import find_packages, setup

package_name = 'library_robot_mission'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Muhammad Mustafa Khan',
    maintainer_email='Mustafahan786@users.noreply.github.com',
    description='FetchBook action server and client for the library robot.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'fetch_book_server = library_robot_mission.fetch_book_server:main',
            'fetch_book = library_robot_mission.fetch_book:main',
        ],
    },
)
