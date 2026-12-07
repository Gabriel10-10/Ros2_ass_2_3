from setuptools import setup

package_name = 'aisd_speaking'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Florin Loic Temgoua',
    description='ROS 2 assignment speech pipeline',
    license='UNLICENSED',
    entry_points={'console_scripts': ['speak = aisd_speaking.speak:main']},
)
