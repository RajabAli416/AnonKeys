from setuptools import setup, find_packages

setup(
    name="password-manager",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        'tkinter',
    ],
    entry_points={
        'console_scripts': [
            'password-manager=gui:main',
        ],
    },
    author="Cocks",
    description="A secure password manager application",
) 