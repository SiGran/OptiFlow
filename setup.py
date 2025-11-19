"""
Setup configuration for OptiFlow package.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file for long description
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

setup(
    name='optiflow',
    version='0.2.0',
    author='Simon @LEOMO',
    description='A Python toolkit for processing and converting motion capture data from OptiTrack Motive and C3D files',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/SiGran/OptiFlow',
    py_modules=['exportc3d', 'exporttak', 'utils', 'config_manager'],
    python_requires='>=3.7',
    install_requires=[
        'ezc3d>=1.4.0',
        'pandas>=1.3.0',
        'numpy>=1.20.0',
        'pyyaml>=5.4.0',
        'tqdm>=4.60.0',
    ],
    extras_require={
        'dev': [
            'pytest>=7.0.0',
            'black>=22.0.0',
            'flake8>=4.0.0',
            'mypy>=0.950',
        ],
    },
    entry_points={
        'console_scripts': [
            'optiflow-c3d=exportc3d:main',
        ],
    },
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Science/Research',
        'Topic :: Scientific/Engineering :: Bio-Informatics',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    keywords='motion-capture biomechanics c3d optitrack motive data-processing',
)
